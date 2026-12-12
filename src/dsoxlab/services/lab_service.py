"""Orchestration métier : actions sur les labs."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..config import read_context
from ..discovery.repo import find_meta_yml
from ..discovery.scanner import discover_labs
from ..i18n import _, langue_a_transmettre
from ..interrupt import Interrupted, Stage
from ..models.hint import HintFile
from ..models.lab import LabDefinition
from ..runtimes.base import EventCallback, SessionSpec
from ..runtimes.manager import RuntimeManager
from ..sessions.store import (
    hint_requests_for,
    hints_cost_total,
    hints_used_count,
    record_result,
)
from ..utils.shell import CommandError, run_command
from ..validators.metadata import MetadataReport, validate_metadata
from ..validators.structure import StructureReport, validate_structure
from .rapport_de_criteres import (
    PLUGIN,
    ResultatDeCritere,
    arguments_du_plugin,
    environnement_du_plugin,
    lire_rapport,
    regrouper_par_declaration,
)
from .revision_catalogue import revision_du_catalogue
from .tentative import (
    criteres_en_json,
    empreinte_du_lab,
    indices_vus_en_json,
    nouvel_identifiant,
)

_manager = RuntimeManager()


@dataclass
class CheckResult:
    ok: bool
    output: str
    passed: int
    total: int
    #: Les tests collectés qui n'ont PAS été exécutés. Sans ce compte, une
    #: suite entièrement skippée se confondait avec une suite entièrement
    #: ratée : `total` les comptait, donc `a_mesure()` répondait oui.
    skipped: int = 0
    #: Le rapport structuré de pytest, un résultat par critère (lot A, 0.8.0).
    #: ``None`` veut dire INCONNU : rapport absent, tronqué ou illisible, et
    #: l'appelant garde alors le chemin texte (``echecs_de_tests``). Rien dans
    #: le score, l'affichage ou les codes de sortie ne le lit encore.
    criteres: tuple[ResultatDeCritere, ...] | None = None


@dataclass(frozen=True)
class ScoreResult:
    """Un lab validé et noté : ce que les tests ont donné, et ce que ça vaut.

    ``hints_cost`` est ce que les indices demandés ont retiré du barème, et
    ``max_score`` reste le barème PLEIN du lab (pas le barème amputé) : on veut
    pouvoir afficher « 70/100, dont 20 de pénalité d'indices » plutôt qu'un
    « 70/80 » qui masquerait le coût des indices.
    """

    check: CheckResult
    score: int
    max_score: int
    hints_used: int
    hints_cost: int

    blocking_failed: tuple[str, ...] = ()
    """Les contrôles bloquants que cette exécution a ratés.

    Vide dans l'immense majorité des cas : seuls les labs qui déclarent
    ``exam_blocking_checks`` peuvent en porter. Non vide, l'épreuve est refusée
    quel que soit le total, et l'appelant doit le DIRE : « 80 sur 100, recalé »
    sans explication se lit comme un bug du moteur.
    """

    enregistre: bool = True
    """L'exécution a-t-elle été inscrite dans l'historique ?

    Faux quand rien n'a pu être mesuré : voir ``evaluate_lab``. L'appelant doit
    alors dire qu'aucun test n'a été collecté, et surtout ne pas présenter le
    0 comme une note.
    """


def _parse_counts(output: str) -> tuple[int, int, int]:
    """Extrait (passed, total, skipped) depuis la sortie de pytest.

    On lit la ligne de RÉSUMÉ que pytest produit lui-même ("3 failed, 1 passed
    in 0.02s") : c'est la seule source fiable.

    Compter les occurrences de " PASSED"/" FAILED"/" ERROR" dans la sortie
    brute — ce que faisait cette fonction — est faux dès qu'un lab manipule ces
    mots : les messages d'assertion les affichent. Un lab qui filtre des lignes
    « ERROR » (l1-get-help, l1-grep-regex, l1-redirections-pipes…) gonflait son
    total, et le score de l'apprenant s'en trouvait FAUSSÉ : 1/5 au lieu de
    1/4. Bug vécu, trouvé en jouant les labs.
    """
    # La dernière ligne qui porte un compte est le résumé final : les lignes
    # de verdict par test ("… PASSED [ 25%]") n'ont pas ce format.
    resumes = [
        ligne
        for ligne in output.splitlines()
        if re.search(r"\b\d+ (passed|failed|error|skipped)", ligne)
    ]
    resume = resumes[-1] if resumes else ""

    def _compte(mot: str) -> int:
        m = re.search(rf"(\d+) {mot}", resume)
        return int(m.group(1)) if m else 0

    passed = _compte("passed")
    skipped = _compte("skipped")
    total = passed + _compte("failed") + _compte("error") + skipped

    if total == 0:
        # Aucun résumé exploitable (pytest a planté avant) : on retombe sur le
        # comptage des verdicts, ancré sur le format "<nodeid> VERDICT" pour ne
        # pas ramasser les mots présents dans les messages.
        verdicts = re.findall(r"::\S+\s+(PASSED|FAILED|ERROR|SKIPPED)\b", output)
        passed = verdicts.count("PASSED")
        skipped = verdicts.count("SKIPPED")
        total = len(verdicts)
    return passed, total, skipped


def _resultat(
    output: str,
    *,
    ok: bool,
    criteres: tuple[ResultatDeCritere, ...] | None = None,
) -> CheckResult:
    """Un CheckResult lu dans une sortie de pytest, comptes compris.

    Les deux chemins d'exécution de `check_lab` en construisent un, et ils
    répétaient le même trio. Un seul endroit compte, donc un seul endroit à
    corriger le jour où pytest change le format de son résumé.
    """
    passed, total, skipped = _parse_counts(output)
    return CheckResult(
        ok=ok, output=output, passed=passed, total=total, skipped=skipped,
        criteres=criteres,
    )


@dataclass(frozen=True)
class EchecDeTest:
    """Un test en échec, tel qu'on peut le dire à un apprenant.

    ``message`` est l'assertion que l'AUTEUR DU LAB a écrite, et c'est la pièce
    la plus précieuse : les labs de ce contrat y mettent le geste de réparation
    (« Crée le fichier, par exemple : mkdir -p reponses && echo … »). Il vaut
    ``None`` quand l'échec n'en portait pas, ce qui est le cas d'une erreur de
    collecte.
    """

    nom: str
    message: str | None = None
    #: Le libellé du critère déclaré qui couvre ce test, quand le lab en déclare
    #: (``criteria:``). Il l'emporte sur le nom de la fonction (issue #472).
    libelle: str | None = None

    @property
    def phrase(self) -> str:
        """Le libellé du critère déclaré, sinon le nom du test lu comme une phrase.

        Les labs nomment leurs tests en phrases (``test_le_mot_du_cours``)
        précisément pour qu'ils se lisent : il n'y a qu'à retirer le préfixe et
        les tirets bas. Mais un nom de fonction ne porte ni accent ni apostrophe :
        ``test_le_mot_de_l_indice`` donnait « le mot de l indice ».
        """
        if self.libelle:
            return self.libelle
        return self.nom.removeprefix("test_").replace("_", " ")


#: Début d'une section de la zone FAILURES : ``____ test_nom ____``.
# L'en-tête d'une section ``FAILURES``. Mesuré sur pytest le 2026-11-03, elle
# prend TROIS formes, et l'ancien motif n'en reconnaissait qu'une :
#
#     ___ TestUneClasse.test_en_classe ___     la classe est séparée par un POINT
#     ___ test_simple ___
#     ___ test_parametre[a-1] ___              le cas est entre CROCHETS
#
# `(\w+)` ne contient ni point ni crochet : les deux formes extrêmes ne
# correspondaient donc pas, et leur message d'assertion était perdu. Ce n'était
# pas théorique : trois labs du catalogue emploient `parametrize`, et le message
# perdu est justement la phrase bilingue que l'auteur du lab a écrite pour
# l'apprenant. Le nom capturé est celui de la FONCTION, classe retirée, pour
# qu'il s'apparie avec ce que `_nom_du_test` lit de la ligne `FAILED`.
_SECTION_ECHEC = re.compile(
    r"^_{3,}\s*(?:[\w\[\]./-]+::)?([\w.]+?)(?:\[[^\]]*\])?\s*_{3,}$"
)

#: Première ligne du message d'assertion dans cette section.
_MESSAGE_ECHEC = re.compile(r"^E\s{2,}(?:\w*(?:Error|Exception|Failed)\s*:\s*)?(.+)$")


def echecs_de_tests(output: str) -> list[EchecDeTest]:
    """Les tests que pytest a déclarés en échec, avec leur message, sans trace.

    Pourquoi cette fonction existe
    ------------------------------

    ``check`` déversait ``result.output`` en entier dès qu'un test échouait.
    Mesuré sur le lab de démonstration et ses trois tests rouges : **26 lignes**
    de traceback avant le panneau de résultat, dont deux chemins absolus repliés
    sur trois lignes chacun, un ``assert False``, un
    ``+ where exists = PosixPath(...).exists`` et deux séparateurs de section.

    Mais **tout** n'était pas du bruit, et c'est le piège : au milieu de ces 26
    lignes se trouvait la phrase que l'auteur du lab avait écrite dans son
    ``assert``, avec le geste de réparation. La première version de cette
    fonction ne rendait que les noms des tests, et jetait donc l'information la
    plus utile de l'écran. C'est une capture avant/après qui l'a montré, pas une
    mesure : le compteur de lignes de trace, lui, était satisfait.

    Deux formats de nodeid sont lus, parce que pytest produit l'un ou l'autre
    selon la largeur du terminal et la présence de ``-q`` :

    - la section « short test summary info » : ``FAILED chemin::test_nom`` ;
    - les verdicts par test : ``chemin::test_nom FAILED``.

    Et le message est repris de la zone ``FAILURES``, qui est la seule à le
    porter. Un test sans section ``FAILURES`` (erreur de collecte) rend donc un
    ``EchecDeTest`` sans message, et l'appelant n'a qu'un nom à montrer.

    Rend une liste vide quand rien n'est reconnaissable, ce qui est le cas si
    pytest a planté avant de collecter : l'appelant doit alors montrer la sortie
    brute, puisqu'elle est tout ce qui existe.
    """
    messages = _messages_par_test(output)
    noms: list[str] = []
    for ligne in output.splitlines():
        depouillee = ligne.strip()
        if depouillee.startswith(("FAILED", "ERROR")) or re.search(
            r"::\S+\s+(FAILED|ERROR)\b", depouillee
        ):
            # Le nodeid peut être replié par pytest sur un terminal étroit :
            # on cherche le nom du test, pas la ligne entière.
            nom = _nom_du_test(depouillee)
            if nom and nom not in noms:
                noms.append(nom)
    return [EchecDeTest(nom=nom, message=messages.get(nom)) for nom in noms]


def _nom_du_test(ligne: str) -> str | None:
    """Le nom de la FONCTION de test, et non celui de sa classe.

    Mesuré sur pytest le 2026-11-03, trois formes de la ligne ``FAILED`` :

        FAILED t.py::TestUneClasse::test_en_classe - AssertionError: ...
        FAILED t.py::test_simple - AssertionError: ...
        FAILED t.py::test_parametre[a-1] - AssertionError: ...

    La lecture précédente prenait le PREMIER segment ``::``, donc
    ``TestUneClasse`` sur la première forme. Deux conséquences, et la seconde
    était silencieuse : l'apprenant lisait un nom de classe au lieu du test, et
    surtout un ``exam_blocking_checks`` nommant un test rangé dans une classe
    n'aurait jamais correspondu. L'exigence critique aurait été **désarmée sans
    un mot**, ce qui est exactement le défaut que ce champ existe pour fermer.

    La recherche est bornée au nodeid, et c'est nécessaire : le message qui suit
    peut lui aussi porter des ``::``, et prendre le dernier segment de la ligne
    entière rendrait alors un fragment de message.
    """
    # `FAILED <nodeid> - <message>` : on coupe avant le message.
    tete = ligne.split(" - ", 1)[0]
    segments = re.findall(r"::(\w+)", tete)
    return segments[-1] if segments else None


def _sections_dechec(output: str) -> dict[str, list[str]]:
    """La zone ``FAILURES`` découpée par test : nom du test, lignes brutes.

    Séparé de l'extraction du message pour une raison mesurable : la version
    qui faisait les deux dans une seule boucle atteignait une complexité
    cognitive de 23, pour cinq ``continue`` et un état à trois variables. Le
    garde-fou du dépôt l'a refusée, et il avait raison.
    """
    sections: dict[str, list[str]] = {}
    courant: str | None = None
    for ligne in output.splitlines():
        entete = _SECTION_ECHEC.match(ligne.strip())
        if entete:
            # La classe est retirée : la section s'appelle `Classe.test`, et
            # l'appelant cherche `test`.
            courant = entete.group(1).rsplit(".", 1)[-1]
            # `setdefault` et non `= []` : un test paramétré ouvre UNE section
            # par cas, toutes sous le même nom. Réinitialiser ne gardait que le
            # dernier cas ; en conservant les lignes, `_message_de_section`
            # rend le message du PREMIER, qui est le premier à avoir cassé.
            sections.setdefault(courant, [])
        elif courant is not None:
            sections[courant].append(ligne)
    return sections


def _message_de_section(lignes: list[str]) -> str | None:
    """Ce que l'auteur du lab a écrit dans son ``assert``, et rien d'autre.

    Seules les lignes préfixées par ``E`` portent le message. La lecture
    s'arrête au premier ``assert`` : ce qui suit est la reconstruction que
    pytest fait de l'expression (``+ where False = exists()``), utile à un
    développeur et illisible pour qui apprend l'administration d'un système.
    """
    retenues: list[str] = []
    for ligne in lignes:
        if not ligne.startswith("E"):
            continue
        corps = _MESSAGE_ECHEC.match(ligne)
        if corps is None:
            continue
        texte = corps.group(1).strip()
        if texte.startswith(("assert", "+ where", "+  where")):
            break
        retenues.append(texte)
    return "\n".join(retenues).strip() or None


def _messages_par_test(output: str) -> dict[str, str]:
    """Le message d'assertion de chaque test en échec, s'il en a un."""
    trouves = {
        nom: _message_de_section(lignes)
        for nom, lignes in _sections_dechec(output).items()
    }
    return {nom: message for nom, message in trouves.items() if message}


def blocages_rates(lab: LabDefinition, result: CheckResult) -> tuple[str, ...]:
    """Les contrôles bloquants du lab que cette exécution a ratés.

    Écrite une fois, et appelée à deux endroits : `evaluate_lab`, qui inscrit
    le résultat, et `submit`, qui le dit à l'apprenant. La dupliquer serait
    s'exposer à ce que les deux divergent en silence, et c'est exactement le
    défaut que cette fonctionnalité corrige.

    Le croisement se fait sur le NOM du test, que `echecs_de_tests` extrait
    déjà pour l'affichage : aucune analyse de plus, et surtout pas une seconde
    exécution de pytest. L'ordre suit celui que le lab déclare, pour que le
    message soit stable d'une exécution à l'autre.
    """
    rates = {echec.nom for echec in echecs_de_tests(result.output)}
    return tuple(nom for nom in lab.exam_blocking_checks if nom in rates)


def compute_score(passed: int, total: int, max_score: int, hints_cost: int) -> int:
    """Note un lab : proportion de tests réussis, appliquée au barème amputé des indices.

    Le coût des indices est retiré du barème AVANT la règle de trois, et non du
    score final : demander de l'aide plafonne ce qu'on peut obtenir, plutôt que
    de pénaliser après coup quelqu'un qui a tout réussi. Le barème ne descend
    jamais sous zéro, donc un apprenant qui a consommé tous les indices obtient
    0, jamais un score négatif.

    ``total`` à zéro (pytest n'a pas pu collecter) rend 0 : on ne devine pas un
    score depuis une exécution qui n'a rien mesuré.
    """
    if total <= 0:
        return 0
    base = max(0, max_score - hints_cost)
    return round((passed / total) * base)


def a_mesure(result: CheckResult) -> bool:
    """L'exécution a-t-elle mesuré quelque chose ?

    Un seul endroit décide, parce que deux lecteurs en dépendent :
    ``evaluate_lab`` pour savoir s'il enregistre, et la sortie machine pour
    dire à un programme si la note vaut quelque chose. Dupliquer la règle la
    ferait diverger le jour où elle change.
    """
    # Mesurer, c'est EXÉCUTER. Cinq tests collectés puis skippés donnent un
    # `total` de cinq et n'ont rien mesuré : l'ancien `total > 0` répondait
    # oui, et le moteur inscrivait un 0 dans l'historique d'un lab que
    # personne n'avait joué, sous une ligne annonçant le succès.
    return result.total > result.skipped


def evaluate_lab(root: Path, lab: LabDefinition, result: CheckResult) -> ScoreResult:
    """Note un ``CheckResult`` et l'enregistre dans l'historique de l'apprenant.

    Cette fonction était le cœur de ``_run_check`` dans ``cli.py``, où elle
    était entrelacée avec des ``typer.Exit`` et des appels d'affichage : toute
    autre interface (TUI, export) aurait dû redupliquer la formule de score.
    Elle n'imprime rien et ne traduit rien ; l'appelant présente le résultat.
    """
    hint_file = HintFile.load(lab.path / "challenge")
    max_score = hint_file.points
    hints_cost = hints_cost_total(root, lab.id)
    used = hints_used_count(root, lab.id)
    score = compute_score(result.passed, result.total, max_score, hints_cost)

    # LES CONTRÔLES BLOQUANTS QUI ONT ÉCHOUÉ, croisés sur le nom du test.
    #
    # `echecs_de_tests` extrait déjà ces noms pour l'affichage : il n'y a rien
    # de nouveau à analyser, et surtout pas une seconde exécution de pytest.
    # L'ordre suit celui que le lab déclare, pour que le message soit stable
    # d'une exécution à l'autre.
    blocking_failed = blocages_rates(lab, result)
    # TOUS les contrôles ratés, et pas seulement les bloquants : ce sont eux
    # qui disent à l'apprenant sur quoi revenir. Le verdict se passe de cette
    # liste, l'apprenant non.
    echecs_nommes = tuple(echec.nom for echec in echecs_de_tests(result.output))

    # DEUX CAS N'INSCRIVENT RIEN, et ils ne disent pas la même chose.
    #
    # Un lab `validation` défend un guide publié : ses tests mesurent des
    # FAITS, pas une personne. Inscrire une note reviendrait à noter le guide,
    # et à faire entrer dans la progression d'un apprenant une avancée qui
    # n'est pas la sienne.
    #
    # Une exécution qui n'a RIEN mesuré, elle, est un accident : pytest n'a pas
    # pu collecter, faute d'un conftest qui lève, d'une machine injoignable ou
    # d'une dépendance absente. Inscrire ce 0 le rendrait indiscernable d'un
    # lab tenté et raté, `status` afficherait « validé », et `next` sauterait
    # un lab que l'apprenant n'a jamais pu jouer.
    if not lab.is_exercise or not a_mesure(result):
        return ScoreResult(
            check=result,
            score=score,
            max_score=max_score,
            hints_used=used,
            hints_cost=hints_cost,
            blocking_failed=blocking_failed,
            enregistre=False,
        )

    record_result(
        root,
        lab_id=lab.id,
        # `or ""` : la colonne `section` est NOT NULL, et un lab qu'aucune
        # règle n'a rattaché n'en a pas. Vide se filtre comme absent ; None
        # ferait lever l'insertion.
        section=lab.section or "",
        score=score,
        max_score=max_score,
        passed_tests=result.passed,
        total_tests=result.total,
        hints_used=used,
        blocking_failed=blocking_failed,
        failed_checks=echecs_nommes,
        # Ce que la tentative consigne pour être relue plus tard (#336, lot B).
        # Calculé ICI, juste avant l'inscription : `reset` efface les demandes
        # d'indices, et la révision du catalogue peut changer entre deux checks.
        attempt_id=nouvel_identifiant(),
        lab_digest=empreinte_du_lab(lab),
        catalog_revision=revision_du_catalogue(root),
        criteria=criteres_en_json(result.criteres),
        hints_seen=indices_vus_en_json(hint_requests_for(root, lab.id), hint_file),
    )
    return ScoreResult(
        check=result,
        score=score,
        max_score=max_score,
        hints_used=used,
        hints_cost=hints_cost,
        blocking_failed=blocking_failed,
    )


def get_all_labs(root: Path, lang: str = "en") -> list[LabDefinition]:
    return discover_labs(root, lang=lang)


def find_lab(labs: list[LabDefinition], lab_id: str) -> LabDefinition:
    """Le lab d'identifiant ``lab_id`` dans un catalogue déjà balayé.

    Extrait de :func:`get_lab` pour que la CLI, qui a besoin du balayage
    complet (elle y lit aussi les fichiers écartés), n'ait pas à en refaire un
    second ni à recopier le message d'erreur.
    """
    for lab in labs:
        if lab.id == lab_id:
            return lab
    raise ValueError(_("err_lab_not_found", lab_id=lab_id))


def get_lab(root: Path, lab_id: str, lang: str = "en") -> LabDefinition:
    return find_lab(discover_labs(root, lang=lang), lab_id)


def run_lab(
    lab: LabDefinition,
    target_name: str | None = None,
    *,
    on_event: EventCallback | None = None,
    root: Path | None = None,
) -> None:
    """Prépare et démarre l'environnement du lab (setup uniquement).

    ``root`` sert à retenir le point de départ du travail, ce qui permet à
    ``dsoxlab status`` de distinguer plus tard un lab *prêt* d'un lab *en
    cours*. Il est optionnel pour ne casser aucun appelant, et l'enregistrement
    n'a lieu qu'**après** un démarrage réussi : marquer un départ qui n'a pas eu
    lieu ferait dire « en cours » d'un lab que rien n'a préparé.
    """
    runtime = _manager.get(lab)
    runtime.start(lab, target_name, on_event=on_event)
    if root is not None:
        from .lab_state import enregistrer_depart

        enregistrer_depart(root, lab)


def open_lab_session(lab: LabDefinition) -> None:
    """Ouvre une session interactive dans le répertoire du lab (bloquant pour shell)."""
    runtime = _manager.get(lab)
    runtime.open_session(lab)


def lab_session_spec(lab: LabDefinition) -> SessionSpec | None:
    """Décrit la session interactive du lab sans l'ouvrir.

    Permet d'afficher la commande à taper plutôt que de l'exécuter, et laisse
    une interface qui ne peut pas céder son TTY choisir son mode d'attachement.
    """
    runtime = _manager.get(lab)
    return runtime.session_spec(lab)


def stop_lab(lab: LabDefinition, target_name: str | None = None) -> None:
    runtime = _manager.get(lab)
    runtime.stop(lab, target_name)


def reset_lab(
    lab: LabDefinition,
    target_name: str | None = None,
    *,
    on_event: EventCallback | None = None,
) -> None:
    """Remet le lab à l'état initial (clean + start)."""
    runtime = _manager.get(lab)
    runtime.reset(lab, target_name, on_event=on_event)


def clean_lab(
    lab: LabDefinition,
    target_name: str | None = None,
    *,
    on_event: EventCallback | None = None,
) -> None:
    """Supprime toutes les ressources créées par le lab."""
    runtime = _manager.get(lab)
    runtime.clean(lab, target_name, on_event=on_event)


def lab_status(lab: LabDefinition, target_name: str | None = None) -> str:
    runtime = _manager.get(lab)
    return runtime.status(lab, target_name)


def resolve_pytest_cmd(repo_root: Path) -> list[str] | None:
    """Trouve la bonne façon de lancer pytest avec testinfra disponible.

    Publique parce que ``doctor`` doit diagnostiquer **exactement** ce que
    ``check`` exécutera. Tant que le diagnostic cherchait un binaire dans le
    PATH de son côté, il annonçait un pytest introuvable là où ``check``
    tournait très bien via l'environnement de l'outil.

    Ordre de résolution :

    1. ``sys.executable -m pytest`` (l'env du tool dsoxlab — pytest +
       pytest-testinfra sont déclarés en dependencies de dsoxlab donc
       installés par ``uv tool install dsoxlab``). C'est le mode
       cible : l'apprenant n'a rien à installer localement, dsoxlab
       embarque tout. Le subprocess hérite du PYTHONPATH du tool dsoxlab
       et peut importer ``dsoxlab.*`` depuis le conftest.py du repo de labs.
    2. ``<repo_root>/.venv/bin/pytest`` (fallback venv local).
    3. ``uv run pytest`` dans le repo (uv crée/sync à la volée).
    4. ``pytest`` système.

    Retourne ``None`` si vraiment aucun pytest disponible (rare —
    nécessite que dsoxlab ait été mal installé).
    """
    # Test rapide : dsoxlab tool a bien pytest dans son env ?
    try:
        import pytest as _pytest_check  # noqa: F401
        return [sys.executable, "-m", "pytest"]
    except ImportError:
        pass  # dsoxlab installé sans pytest (cas rare, fallback ci-dessous)

    venv_pytest = repo_root / ".venv" / "bin" / "pytest"
    if venv_pytest.is_file():
        return [str(venv_pytest)]

    uv_path = shutil.which("uv")
    if uv_path:
        return [uv_path, "run", "--quiet", "pytest"]

    pytest_path = shutil.which("pytest")
    if pytest_path:
        return [pytest_path]

    return None


_PYTEST_VERDICT_RE = re.compile(
    r"^(?P<nodeid>\S+::\S+)\s+(?P<verdict>PASSED|FAILED|ERROR|SKIPPED|XFAIL|XPASS)"
)


def _collect_test_count(
    pytest_cmd: list[str],
    tests_dir: Path,
    repo_root: Path,
    env: dict[str, str],
) -> int:
    """Compte les tests via ``pytest --collect-only -q``.

    Retourne 0 si la collecte échoue (pytest streame quand même les
    verdicts, donc on peut afficher une barre indéterminée).
    """
    try:
        result = run_command(
            [*pytest_cmd, "--collect-only", "-q", str(tests_dir)],
            cwd=repo_root,
            timeout=60,
            check=False,
            env=env,
        )
    except CommandError:
        return 0
    if not result.ok:
        return 0
    # Format pytest -q : une ligne par test, puis ligne vide, puis "N tests collected".
    m = re.search(r"(\d+)\s+tests?\s+collected", result.stdout)
    if m:
        return int(m.group(1))
    # Fallback : compter les lignes nodeid (contenant "::").
    return sum(1 for line in result.stdout.splitlines() if "::" in line)


def check_lab(
    lab: LabDefinition,
    *,
    target: str | None = None,
    on_event: Callable[[dict[str, Any]], None] | None = None,
) -> CheckResult:
    """Lance les tests pytest du lab et retourne un CheckResult détaillé.

    ``target`` sélectionne la target du lab (``runtime.targets[].name``) sur
    laquelle les tests doivent porter. Son FQDN est exporté aux tests via
    ``DSOXLAB_TARGET_HOST`` : c'est ce qui permet à un lab multi-distrib
    d'être réellement validé sur la distrib choisie, au lieu que les tests
    codent un hôte en dur. Si ``target`` est None, la target ``default`` du
    lab est utilisée.

    Si ``on_event`` est fourni, les évènements suivants sont émis pour
    afficher une progress bar côté CLI :

    - ``{"type": "collected", "total": int}`` une fois après collecte.
    - ``{"type": "verdict", "nodeid": str, "verdict": "PASSED"|"FAILED"|...}``
      pour chaque test terminé.
    - ``{"type": "log", "line": str}`` pour les autres lignes (header,
      tracebacks, summary). Le caller décide de les afficher ou non.
    """
    tests_dir = lab.path / "challenge" / "tests"
    if not tests_dir.is_dir():
        return CheckResult(
            ok=False,
            output="Répertoire challenge/tests/ introuvable",
            passed=0, total=0,
        )

    meta_path = find_meta_yml(lab.path)
    repo_root = meta_path.parent if meta_path else lab.path.parent
    pytest_cmd = resolve_pytest_cmd(repo_root)
    if pytest_cmd is None:
        return CheckResult(
            ok=False,
            output=(
                "pytest introuvable. Réinstalle dsoxlab :\n"
                "  uv tool install --force dsoxlab\n"
                "(pytest+pytest-testinfra sont embarqués dans le tool)."
            ),
            passed=0, total=0,
        )

    # Désactive la fixture _apply_lab_state (rejouerait solution.yaml
    # côté formateur, écrasant le travail manuel de l'apprenant).
    env = os.environ.copy()
    env.setdefault("LAB_NO_REPLAY", "1")
    # Le répertoire d'état du lab (#298) : la préparation y range ce que les
    # tests doivent connaître sans l'exposer dans le workdir.
    from .lab_state import repertoire_etat

    env["LAB_STATE_DIR"] = str(repertoire_etat(repo_root, lab.id))

    # Les messages d'un test suivent la langue choisie par l'apprenant, qu'elle
    # vienne de son contexte, de sa locale ou de la variable.
    env["DSOXLAB_LANG"] = langue_a_transmettre(read_context(repo_root).lang)

    # Expose aux tests le FQDN de la target choisie. Sans ça, un lab
    # multi-distrib ne peut que coder son hôte en dur : la target Ubuntu
    # serait déclarée mais jamais testée — le contrat mentirait.
    resolved = lab.runtime.target(target)
    if target and resolved is None:
        declared = ", ".join(t.name for t in lab.runtime.targets) or "aucune"
        return CheckResult(
            ok=False,
            output=(
                f"Target '{target}' inconnue pour le lab {lab.id}.\n"
                f"Targets déclarées : {declared}."
            ),
            passed=0, total=0,
        )
    if resolved is not None and resolved.host:
        env["DSOXLAB_TARGET_HOST"] = resolved.host

    return _check_avec_rapport(lab, pytest_cmd, tests_dir, repo_root, env, on_event)


def _check_avec_rapport(
    lab: LabDefinition,
    pytest_cmd: list[str],
    tests_dir: Path,
    repo_root: Path,
    env: dict[str, str],
    on_event: Callable[[dict[str, Any]], None] | None,
) -> CheckResult:
    """Joue pytest avec le plugin du rapport, puis regroupe les critères déclarés.

    Le rapport vit dans un répertoire temporaire que cette fonction retire. Les
    critères que l'auteur déclare regroupent ses tests sous leur ``id``.
    """
    with tempfile.TemporaryDirectory(prefix="dsoxlab-rapport-") as repertoire:
        rapport = Path(repertoire) / "rapport.jsonl"
        env_rapport = dict(env)
        environnement_du_plugin(env_rapport, rapport)
        if on_event is None:
            resultat = _check_en_bloc(
                pytest_cmd, tests_dir, repo_root, env, env_rapport, rapport
            )
        else:
            resultat = _check_en_flux(
                pytest_cmd, tests_dir, repo_root, env, env_rapport, rapport, on_event
            )
        resultat.criteres = regrouper_par_declaration(
            resultat.criteres, [(c.id, c.tests) for c in lab.criteria]
        )
        return resultat


def _plugin_refuse(output: str, returncode: int) -> bool:
    """pytest a-t-il refusé de démarrer à cause de NOTRE plugin ?

    Le plugin se charge par ``-p`` et ``PYTHONPATH``. Si un lanceur exotique
    écrase cette variable, pytest échoue avant de collecter (mesuré sur pytest
    9.1.1 : une trace ``ImportError: Error importing plugin "dsoxlab_rapport"``
    et un code 1, pas le 4 d'une erreur d'usage) : mieux vaut rejouer sans
    plugin (et sans rapport, donc ``criteres`` à ``None``) que de transformer
    une mesure en panne. On reconnaît le motif à son texte, jamais au code.
    """
    if returncode == 0:
        return False
    return (
        f'Error importing plugin "{PLUGIN}"' in output
        or f"No module named '{PLUGIN}'" in output
    )


def _check_en_bloc(
    pytest_cmd: list[str],
    tests_dir: Path,
    repo_root: Path,
    env: dict[str, str],
    env_rapport: dict[str, str],
    rapport: Path,
) -> CheckResult:
    """Mode legacy : capture en bloc, pas de streaming."""
    try:
        result = run_command(
            [*pytest_cmd, *arguments_du_plugin(), "-v", str(tests_dir)],
            cwd=repo_root,
            timeout=300,
            check=False,
            env=env_rapport,
        )
        output = result.stdout + result.stderr
        if _plugin_refuse(output, result.returncode):
            result = run_command(
                [*pytest_cmd, "-v", str(tests_dir)],
                cwd=repo_root,
                timeout=300,
                check=False,
                env=env,
            )
            return _resultat(result.stdout + result.stderr, ok=result.ok)
        return _resultat(output, ok=result.ok, criteres=lire_rapport(rapport))
    except CommandError as exc:
        return CheckResult(ok=False, output=str(exc), passed=0, total=0)


def _pytest_en_flux(
    commande: list[str],
    repo_root: Path,
    env: dict[str, str],
    on_event: Callable[[dict[str, Any]], None],
) -> tuple[int, list[str]]:
    """Lance pytest ligne par ligne, émet les évènements, rend (code, lignes)."""
    output_lines: list[str] = []
    proc = subprocess.Popen(
        commande,
        cwd=repo_root,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )
    assert proc.stdout is not None
    try:
        for brute in proc.stdout:
            line = brute.rstrip("\n")
            output_lines.append(line)
            m = _PYTEST_VERDICT_RE.match(line)
            if m:
                on_event({
                    "type": "verdict",
                    "nodeid": m.group("nodeid"),
                    "verdict": m.group("verdict"),
                })
            else:
                on_event({"type": "log", "line": line})
    except KeyboardInterrupt:
        # Sans ce nettoyage, pytest survivait à la commande qui l'avait lancé :
        # il continue de piloter la VM du lab pendant que l'apprenant croit
        # avoir tout arrêté, et le processus reste zombie jusqu'à la sortie.
        proc.kill()
        with suppress(subprocess.TimeoutExpired):
            proc.wait(timeout=10)
        # Rien n'est enregistré : une validation interrompue ne vaut pas un
        # 0/100 dans l'historique de l'apprenant.
        raise Interrupted(Stage.TESTS) from None
    return proc.wait(timeout=300), output_lines


def _check_en_flux(
    pytest_cmd: list[str],
    tests_dir: Path,
    repo_root: Path,
    env: dict[str, str],
    env_rapport: dict[str, str],
    rapport: Path,
    on_event: Callable[[dict[str, Any]], None],
) -> CheckResult:
    """Mode streaming : pré-collecte pour le total, puis Popen ligne par ligne."""
    total_collected = _collect_test_count(pytest_cmd, tests_dir, repo_root, env)
    on_event({"type": "collected", "total": total_collected})

    options = ["-v", "--no-header", "--tb=short", str(tests_dir)]
    try:
        rc, lignes = _pytest_en_flux(
            [*pytest_cmd, *arguments_du_plugin(), *options],
            repo_root,
            env_rapport,
            on_event,
        )
        if _plugin_refuse("\n".join(lignes), rc):
            rc, lignes = _pytest_en_flux(
                [*pytest_cmd, *options], repo_root, env, on_event
            )
            return _resultat("\n".join(lignes), ok=(rc == 0))
    except FileNotFoundError as exc:
        return CheckResult(ok=False, output=str(exc), passed=0, total=0)
    return _resultat(
        "\n".join(lignes), ok=(rc == 0), criteres=lire_rapport(rapport)
    )


def validate_all_structure(root: Path) -> list[StructureReport]:
    labs = discover_labs(root)
    return [validate_structure(lab) for lab in labs]


def validate_all_metadata(root: Path) -> list[MetadataReport]:
    labs = discover_labs(root)
    return [validate_metadata(lab) for lab in labs]
