"""``dsoxlab start`` : la séquence, jouée et **montrée** (issue #79).

Pour commencer un lab, il fallait savoir dans quel ordre enchaîner des commandes
dont aucune ne dit qu'elle en suppose une autre : le premier ``run`` d'un lab
``vm`` sur une infrastructure absente échoue, et l'apprenant doit deviner qu'il
lui manquait ``provision``.

Cette commande a pourtant été **révisée avant d'être écrite**, et sa révision
gouverne sa forme. L'argument, tenu dans l'issue :

    Une commande qui enchaîne implicitement contexte, dépendances,
    provisionnement, services, préparation et session rend les échecs plus
    opaques. Quand ``dsoxlab start`` échoue, l'utilisateur doit deviner laquelle
    des six étapes a cassé. C'est précisément le travail que cette milestone
    vient de faire dans l'autre sens.

Et, pour un outil pédagogique : *la séquence est du contenu*. Voir qu'une
infrastructure est provisionnée, puis qu'un lab est préparé, puis qu'une session
s'ouvre, fait partie de ce qu'un apprenant vient apprendre — il devra le faire
sans dsoxlab un jour.

D'où le critère non négociable, écrit dans l'issue :

    ``start`` doit annoncer chaque étape et, en cas d'échec, nommer celle qui a
    cassé et la commande qui la rejoue seule.

Ce module est donc construit à l'envers d'un raccourci. Il n'avale pas la
séquence : il l'**énonce**, étape par étape, avec la commande unitaire de chacune
en regard. Ce qu'il économise, c'est la frappe et l'ordre à connaître — jamais la
compréhension. Un échec nomme son étape, sa commande, et rend le code de sortie
de cette commande, pas un code inventé pour ``start``.

Le verrou, et pourquoi il est pris ici puis rendu
=================================================

``run`` prend le verrou d'écriture lui-même, et le rend **avant** d'ouvrir la
session interactive — sans quoi le ``dsoxlab check`` que l'apprenant y tape
serait refusé par sa propre session. ``start`` ne peut donc pas tenir le verrou
pendant toute sa durée : il le prend pour la seule étape d'infrastructure, le
rend, puis délègue à ``run``. Le tenir plus longtemps ferait sortir ``start`` en
**7** sur son propre verrou, ce qui serait le comble pour une commande dont le
but est de retirer des surprises.
"""

from __future__ import annotations

import logging
import shlex
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated

import typer

from ..i18n import _
from ..models.lab import LabDefinition
from ..models.runtime import RuntimeType
from ..reporting import console, error, info
from ..security.terminal import texte_affichable
from ..services import immersive
from ._commun import (
    LabHomeOption,
    _complete_lab_id,
    _lab,
    _lang,
    _read_repo,
    _root,
    _verrou,
)
from ._socle import app

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Etape:
    """Une étape de la séquence, et la commande qui la rejoue seule.

    ``commande`` n'est pas décorative : c'est elle que le message d'échec donne,
    et c'est elle que l'apprenant apprend en la voyant défiler.
    """

    cle: str
    """Clé i18n du nom de l'étape."""

    commande: str
    """La commande unitaire équivalente, telle qu'on la taperait."""


def _commande_des_prerequis(root: Path | None) -> str:
    """La reprise de l'étape des prérequis : celle qui RÉPARE, et sur ce catalogue (#485).

    ``dsoxlab doctor`` seul ne corrige rien, et lancé depuis un autre répertoire
    il ne voit pas le catalogue : il concluait « Tout est prêt » pendant que
    ``start`` refusait. ``--lab-home`` n'est ajouté que si le répertoire courant
    n'est pas dans le catalogue, pour garder la commande courte dans le cas
    ordinaire.
    """
    commande = ["dsoxlab", "doctor", "--fix"]
    if root is not None and not Path.cwd().resolve().is_relative_to(root.resolve()):
        commande.extend(["--lab-home", str(root)])
    return shlex.join(commande)


def _sequence(
    lab: LabDefinition, section: str | None, *,
    mode_immersif: bool = False, target: str | None = None,
    root: Path | None = None,
) -> list[Etape]:
    """Les étapes que ce lab-ci demande, dans l'ordre, et pas une de plus.

    Deux cas à ne pas confondre, et le premier essai de cette commande l'a
    montré :

    - une étape qui **n'existe pas pour ce lab** est absente. Un lab ``shell``
      n'a aucune infrastructure à monter : annoncer « 3/4 · infrastructure —
      sautée » serait du bruit, et fausserait la numérotation de ce que
      l'apprenant a à retenir ;
    - une étape qui **existe mais est déjà faite** reste annoncée, et dit qu'elle
      n'a rien eu à faire. Retirer le contexte parce qu'il était déjà posé faisait
      passer la séquence de 3 à 2 étapes entre deux exécutions du même lab : un
      total qui bouge est déroutant, et il cachait `dsoxlab use`, que l'apprenant
      devra connaître.
    """
    etapes: list[Etape] = []
    if section is not None:
        etapes.append(Etape("start_step_context", f"dsoxlab use {section}"))
    etapes.append(Etape("start_step_deps", _commande_des_prerequis(root)))
    if lab.runtime.type is not RuntimeType.SHELL:
        etapes.append(Etape("start_step_infra", "dsoxlab provision"))
    commande = ["dsoxlab", "run", lab.id]
    if target is not None:
        commande.extend(["--target", target])
    if mode_immersif:
        commande.append("--immersive")
    etapes.append(Etape("start_step_lab", shlex.join(commande)))
    return etapes


def _annonce(numero: int, total: int, etape: Etape) -> None:
    """Affiche l'en-tête d'une étape, avec sa commande unitaire en regard."""
    console.print(_(
        "start_step",
        number=numero, total=total,
        name=_(etape.cle), command=etape.commande,
    ))


def _echec(numero: int, total: int, etape: Etape) -> None:
    """Nomme l'étape qui a cassé et la commande qui la rejoue. Le critère #79."""
    error(_("start_step_failed", number=numero, total=total, name=_(etape.cle)))
    info(_("start_step_retry", command=etape.commande))


def _hote_repond(adresse: str, *, delai: float = 2.0) -> bool:
    """L'hôte accepte-t-il une connexion SSH ? Une seule question, courte.

    On ne s'authentifie pas : un TCP accepté sur le 22 suffit à distinguer « la
    machine est là » de « la machine a une adresse dans le state ». C'est la
    seule chose que le state ne peut pas dire.
    """
    import socket

    try:
        with socket.create_connection((adresse, 22), timeout=delai):
            return True
    except OSError:
        return False


def _hotes_a_monter(root: Path, hotes: list[str] | None = None) -> list[str]:
    """Les FQDN qu'il faut encore monter : sans adresse, ou qui ne répondent pas.

    C'est la primitive, et elle NOMME les hôtes au lieu de rendre un booléen,
    parce que deux questions en dépendent et qu'elles doivent recevoir la même
    réponse : *quoi provisionner* (``_monter_l_infra``) et *quelle mémoire
    demander* (``_verifier_les_dependances``). Un hôte qui tourne déjà a sa
    mémoire comptée dans le ``MemAvailable`` du poste : la redemander, c'est la
    compter deux fois, et un second ``start`` sur une infrastructure déjà
    debout sortait alors en code 2 sur une machine juste dimensionnée.

    ``hotes`` restreint aux FQDN du lab joué (issue #358). Sans cette
    restriction, le jugement portait sur tout le catalogue et rendait « à
    monter » dès qu'un hôte n'avait pas d'adresse, **sans même sonder** : sur le
    catalogue Kubernetes, 61 labs sur 66 ne visent qu'un hôte, et exiger les
    trois rendait les 66 injouables sur une machine à 8 Go alors qu'aucun ne
    demande plus de 6656 Mo. Un FQDN étranger au catalogue est écarté, et une
    restriction qui n'en retient aucun retombe sur le catalogue entier : les
    replis vont vers le pire cas, jamais vers le plus petit.

    Deux conditions pour qu'un hôte compte comme prêt, et la seconde a été
    apprise à l'usage : il a une adresse dans le state, **et** il répond.

    Se contenter de l'adresse produisait un enchaînement absurde, mesuré dans
    l'appliance : ``provision`` sortait en 8 sur « les hôtes n'ont pas répondu
    dans le délai imparti : l'infrastructure existe, mais elle n'est pas
    utilisable en l'état », et le ``start`` relancé juste après — donc relancé
    PRÉCISÉMENT parce que rien ne répondait — annonçait « déjà provisionné,
    rien à reconstruire », puis échouait plus loin sur un UNREACHABLE brut
    d'Ansible que rien ne reliait à la cause.

    Sonder coûte au pire deux secondes par hôte, et rien quand tout répond.
    """
    from ..infra.inventory import build_inventory, read_terraform_outputs

    repo_meta = _read_repo(root)
    if repo_meta is None or not repo_meta.infra.hosts:
        return []
    declares = [h.name for h in repo_meta.infra.hosts]
    if hotes is not None and not hotes:
        # Le lab ne demande aucun hôte : il n'y a rien à monter pour lui. Un
        # lab `shell` est dans ce cas, et lui faire monter le catalogue serait
        # provisionner des VM qu'il n'utilise pas. `None`, lui, veut dire
        # « pas de restriction », donc tout le catalogue.
        return []
    # Le repli vise les hôtes COMMUNS : un hôte optionnel ne se monte que pour
    # un lab qui le cite par son nom (issue #365).
    communs = [h.name for h in repo_meta.infra.common_hosts]
    vises = [fqdn for fqdn in (hotes or communs) if fqdn in declares] or communs
    try:
        sorties = read_terraform_outputs(repo_meta)
        inventaire = build_inventory(repo_meta, terraform_outputs=sorties)
    except Exception:  # noqa: BLE001 — une infra illisible est une infra à monter
        return vises
    # L'inventaire est imbriqué sous `all.children`, comme tout inventaire
    # Ansible : lire `labenv` à la racine rendait un dictionnaire vide, donc
    # « à provisionner » **toujours**. Le défaut n'est apparu qu'à l'essai réel,
    # où la relance a remonté une infrastructure déjà debout — un test qui
    # simule cette fonction ne pouvait pas le voir.
    inventorie = (
        inventaire.get("all", {})
        .get("children", {})
        .get("labenv", {})
        .get("hosts", {})
    )
    a_monter = []
    for fqdn in vises:
        variables = inventorie.get(fqdn)
        adresse = variables.get("ansible_host") if isinstance(variables, dict) else None
        if not adresse or not _hote_repond(str(adresse)):
            a_monter.append(fqdn)
    return a_monter


def _infra_prete(root: Path, hotes: list[str] | None = None) -> bool:
    """L'infrastructure est-elle utilisable, ou faut-il (re)jouer provision ?

    Vrai quand il ne reste rien à monter. Voir :func:`_hotes_a_monter`, qui
    porte le jugement et les raisons.
    """
    return not _hotes_a_monter(root, hotes)


@app.command("start", help=_("cmd_start_help"))
def start(
    lab_id: Annotated[str | None, typer.Argument(
        help=_("cmd_start_arg"), autocompletion=_complete_lab_id,
    )] = None,
    target: Annotated[str | None, typer.Option(
        "--target", "-t", help=_("opt_run_target"),
    )] = None,
    lab_home: LabHomeOption = None,
    mode_immersif: Annotated[bool, typer.Option(
        "--immersive", help=_("opt_run_immersive"),
    )] = False,
) -> None:
    """Enchaîne les étapes d'un lab en les annonçant une par une."""
    from ..config import read_context

    root = _root(lab_home)
    lang = _lang(root)

    lab = _resoudre_lab(root, lab_id, lang)
    if mode_immersif:
        try:
            immersive.verifier_lab(lab)
        except RuntimeError as exc:
            error(str(exc))
            raise typer.Exit(2) from None
    contexte = read_context(root)
    # L'étape existe dès que le lab a une section ; elle n'ÉCRIT que si la section
    # change. `start` relancé sur le même lab affiche donc la même séquence, en
    # disant simplement qu'il n'a rien eu à faire.
    section = lab.section
    situation = _Situation(
        root=root,
        lab=lab,
        section=section,
        a_poser=bool(section) and section != contexte.section,
        target=target,
        lab_home=lab_home,
        mode_immersif=mode_immersif,
    )

    etapes = _sequence(
        lab, section, mode_immersif=mode_immersif, target=target, root=root,
    )
    total = len(etapes)
    console.print(_("start_plan", lab_id=texte_affichable(lab.id), total=total))

    for numero, etape in enumerate(etapes, start=1):
        _annonce(numero, total, etape)
        try:
            _ETAPES.get(etape.cle, _derouler_le_lab)(situation)
        except typer.Exit as sortie:
            # Une étape qui s'arrête nomme l'étape et la commande qui la
            # rejoue. Le geste est le même pour toutes, et il n'a pas à être
            # réécrit dans chacune : une étape ajoutée l'aurait oublié.
            if sortie.exit_code:
                _echec(numero, total, etape)
            raise


@dataclass(frozen=True)
class _Situation:
    """Ce que les étapes de `start` ont besoin de savoir, et rien de plus."""

    root: Path
    lab: LabDefinition
    section: str | None
    a_poser: bool
    target: str | None
    lab_home: Path | None
    mode_immersif: bool = False


def _poser_le_contexte(situation: _Situation) -> None:
    section = situation.section
    assert section is not None
    if not situation.a_poser:
        console.print(_("start_context_already", section=texte_affichable(section)))
        return
    # `write_context` préserve les autres champs (niveau, langue, lab actif) :
    # `start` pose une section, il ne réinitialise rien.
    from ..config import write_context

    write_context(situation.root, section=section, level=None)
    console.print(_("start_context_set", section=texte_affichable(section)))


def _verifier_les_dependances(situation: _Situation) -> None:
    from ..services.doctor import DoctorReport, collect_checks

    # `hosts=` restreint le contrôle de ressources aux hôtes de ce lab-ci QUI NE
    # TOURNENT PAS ENCORE (issue #358). Deux défauts se cumulaient :
    #
    #   - `doctor` additionnait la mémoire de TOUT le catalogue, ce contrôle est
    #     requis, et `start` sortait donc en 2 pour un lab qui ne vise qu'une
    #     machine ;
    #   - il ne retirait pas les hôtes DÉJÀ DÉMARRÉS, dont la mémoire est
    #     pourtant déjà prise dans le `MemAvailable` qu'il lit. Un second
    #     `start` la comptait donc deux fois, et refusait sur un poste juste
    #     dimensionné une infrastructure déjà debout.
    #
    # Le diagnostic lancé seul ne passe rien et garde le total du catalogue :
    # c'est une information sur le pire cas, pas un refus.
    def _diagnostiquer() -> DoctorReport:
        return collect_checks(
            situation.root,
            _read_repo(situation.root),
            hosts=_hotes_a_monter(situation.root, _hotes_du_lab(situation)),
            # Les prérequis sont ceux de CE lab : sans cela, le premier lab
            # `shell` d'un catalogue fraîchement cloné était refusé faute de
            # provider et de clé SSH, dont il ne se sert pas (0.11.1).
            lab=situation.lab,
        )

    rapport = _diagnostiquer()
    if any(c.key == "cle_ssh" for c in rapport.failing()) and _creer_la_cle(situation.root):
        rapport = _diagnostiquer()
    manquants = rapport.failing()
    if manquants:
        console.print(_(
            "start_deps_failing",
            components=", ".join(_(f"check_{c.key}") for c in manquants),
        ))
        for controle in manquants:
            if controle.remede is not None:
                for ligne in controle.remede.lignes:
                    console.print(_("start_deps_remede", command=ligne), markup=False)
        raise typer.Exit(2)
    console.print(_("start_deps_ok", count=len(rapport.required)))


def _creer_la_cle(root: Path) -> bool:
    """Crée la clé SSH du catalogue qui manque, et dit ce qui s'est passé (#485).

    Un clone posé par ``catalog add`` n'a jamais de ``ssh/`` : la clé est propre
    au poste et n'est pas versionnée. La créer est le geste d'``instructor
    bootstrap`` et de ``doctor --fix``, sans privilège ni effet hors du
    catalogue. Arrêter ``start`` pour le faire taper n'apprenait rien.
    """
    from ..services.doctor_controles import catalogue as controles

    detail = controles.creer_cle_ssh(root)
    if detail is not None:
        console.print(_("start_cle_ssh_echec", detail=detail), markup=False)
        return False
    console.print(
        _("start_cle_ssh_creee", path=str(root / "ssh" / "id_ed25519.pub")), markup=False,
    )
    return True


def _hotes_du_lab(situation: _Situation) -> list[str]:
    """Les FQDN dont CE lab a besoin, et aucun autre (issue #358).

    La résolution passe par ``resoudre_target``, celle de ``run`` : si les deux
    divergeaient, ``start`` monterait une machine que ``run`` n'utiliserait pas.
    Les rôles comptent, ``Target.hosts()`` les inclut.

    Rend une liste vide quand il n'y a rien à restreindre : un lab ``shell``,
    ou une target qu'on ne sait pas résoudre. Dans ce dernier cas, se rabattre
    sur le catalogue entier est le comportement d'avant, donc sûr : il monte
    peut-être trop, il ne monte jamais trop peu.
    """
    if situation.lab.runtime.type is RuntimeType.SHELL:
        return []
    from ..runtimes.vm import TargetNotResolved, resoudre_target

    try:
        return resoudre_target(situation.lab, situation.target).hosts()
    except TargetNotResolved:
        # Pas à `start` de trancher ici : `run` lèvera avec son message, qui
        # nomme les targets disponibles. L'étape d'infra ne doit pas devancer
        # ce diagnostic par un message plus pauvre.
        return []


def _monter_l_infra(situation: _Situation) -> None:
    from .infrastructure import provisionner

    hotes = _hotes_du_lab(situation)
    if not _hotes_a_monter(situation.root, hotes):
        console.print(_("start_infra_already"))
        return
    # Le verrou couvre la seule étape qui écrit le state, et il est rendu avant
    # `run`, qui prend le sien (voir l'en-tête du module).
    #
    # On provisionne les hôtes DU LAB, et non les seuls manquants : un
    # `provision` partiel laisserait Terraform détruire ce qui n'est pas dans
    # ses cibles. C'est `provisionner` qui reprend sans rien recréer.
    verrou = _verrou(situation.root, "start")
    try:
        provisionner(situation.root, host=hotes or None)
    finally:
        verrou.release()


def _derouler_le_lab(situation: _Situation) -> None:
    """Dernière étape : `run` prépare, montre la mission et ouvre la session.

    On le laisse faire son travail entier plutôt que d'en réimplémenter des
    morceaux : il tient son verrou, ses barres de progression et ses messages,
    et il reste la commande que l'apprenant rejouera seul.
    """
    from .parcours import run

    run(
        lab_id=situation.lab.id, target=situation.target, lab_home=situation.lab_home,
        mode_immersif=situation.mode_immersif,
    )


#: L'aiguillage par clé d'étape. Une étape absente de la table est la dernière,
#: celle qui déroule le lab : c'est `_sequence` qui décide de la liste, et elle
#: la termine toujours par là.
_ETAPES: dict[str, Callable[[_Situation], None]] = {
    "start_step_context": _poser_le_contexte,
    "start_step_deps": _verifier_les_dependances,
    "start_step_infra": _monter_l_infra,
}


def _resoudre_lab(root: Path, lab_id: str | None, lang: str) -> LabDefinition:
    """Le lab demandé, ou celui que ``next`` suggère, ou une phrase qui explique.

    Accepter l'absence d'argument est le seul raccourci que cette commande
    s'autorise, et il est sans ambiguïté : c'est exactement ce que ``dsoxlab
    next`` propose, calculé par le même service.
    """
    if lab_id:
        try:
            return _lab(root, lab_id, lang)
        except ValueError as exc:
            error(str(exc))
            raise typer.Exit(1) from None

    from ..config import read_context
    from ..discovery.scanner import discover_labs
    from ..services.progress_service import next_pending_lab
    from ..sessions.store import get_best_scores

    # Comme `next`, et pour la même raison : l'ordre pédagogique vient du
    # `meta.yml`, pas d'une section active. Sans contexte, on suggère donc dans
    # le catalogue entier plutôt que de refuser.
    contexte = read_context(root)
    labs = [
        lab for lab in discover_labs(root, lang=lang)
        if (not contexte.section or lab.section == contexte.section)
        and (not contexte.level or lab.level == contexte.level)
    ]
    scores = get_best_scores(root, [lab.id for lab in labs])
    suggestion = next_pending_lab(labs, scores)
    if suggestion is None:
        error(_("start_no_suggestion"))
        raise typer.Exit(1)
    info(_("start_suggested", lab_id=texte_affichable(suggestion.id)))
    return suggestion
