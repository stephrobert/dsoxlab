"""Point d'entrée CLI — dsoxlab.

Usage:
    dsoxlab use linux/l1
    dsoxlab list-labs
    dsoxlab show <id>
    dsoxlab run <id>
    dsoxlab check <id>
    dsoxlab reset <id>
    dsoxlab clean <id>
    dsoxlab validate-structure
    dsoxlab doctor
    dsoxlab quit

Convention de ce module : un ``except`` qui a déjà rendu la cause en une phrase
traduite (``error(...)``) sort par ``raise typer.Exit(n) from None``. Le ``from
None`` n'est pas un raccourci, c'est l'affirmation que la cause a été dite à
l'utilisateur, et qu'un chaînage d'exceptions n'ajouterait qu'une trace Python
au-dessus d'un message déjà écrit pour lui. Partout ailleurs, on chaîne.
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Annotated, Any

import typer

from ..config import (
    ActiveContext,
    read_context,
    set_active_lab,
)
from ..i18n import _
from ..interrupt import (
    Interrupted,
)
from ..models.lab import LabDefinition
from ..models.runtime import RuntimeType
from ..reporting import (
    console,
    error,
    info,
    machine,
    note,
    print_progress_table,
    print_scores_table,
    success,
    warn,
)
from ..security.terminal import texte_affichable
from ..services import (
    clean_lab,
    next_pending_lab,
    reset_lab,
)
from ..services.lab_service import a_mesure
from ..sessions.store import (
    get_best_scores,
    get_results,
    reset_hints,
)
from ..utils.fichiers import ecrire_atomiquement
from ._barres import (
    _run_ansible_with_progress,
)
from ._commun import (
    LabHomeOption,
    _catalogue,
    _complete_lab_id,
    _confirmer,
    _dire_si_brouillon,
    _ensure_services,
    _interrompu,
    _lab_a_jouer,
    _lang,
    _resolve_lab,
    _root,
    _stop_services,
    _verrou,
)
from ._socle import app
from ._validation import _run_check

logger = logging.getLogger(__name__)



# ── check ─────────────────────────────────────────────────────────────────────

def _refuser_si_nettoye(root: Path, lab: LabDefinition) -> None:
    """Pas de note pour un lab que `clean` a défait (voir `marquer_nettoye`).

    Sort en 2, comme un `run` qui n'a pas pu préparer le lab : rien n'a été
    mesuré, et ce n'est pas un échec de l'apprenant.
    """
    from ..services.lab_state import est_nettoye

    if est_nettoye(root, lab.id):
        error(_("check_lab_nettoye", lab_id=texte_affichable(lab.id)))
        raise typer.Exit(2)


@app.command("check", help=_("cmd_check_help"))
def check(
    lab_id: Annotated[str | None, typer.Argument(help=_("cmd_check_arg"), autocompletion=_complete_lab_id)] = None,
    target: Annotated[str | None, typer.Option("--target", "-t",
        help=_("opt_check_target"))] = None,
    as_json: Annotated[bool, typer.Option("--json", help=_("opt_json"))] = False,
    lab_home: LabHomeOption = None,
) -> None:
    root = _root(lab_home)
    lab = _resolve_lab(root, lab_id, _lang(root))
    _refuser_si_nettoye(root, lab)
    _dire_si_brouillon(lab, quiet=as_json)
    try:
        result, score, max_score = _run_check(root, lab, target, quiet=as_json)
    except Interrupted as exc:
        _interrompu(exc, f"dsoxlab check {lab.id}")
    if as_json:
        # La sortie brute de pytest est conservée sauf pour une épreuve : c'est
        # là que l'appelant trouve le détail des échecs, qu'aucun compteur ne
        # résume.
        machine.emit({
            "lab": machine.lab_dict(lab),
            "check": {
                "ok": result.ok,
                "passed": result.passed,
                "total": result.total,
                "score": score,
                "max_score": max_score,
                # `recorded` dit si la note vaut quelque chose : une exécution
                # qui n'a rien collecté rend 0 sans être inscrite, et un
                # tableau de bord qui l'ignorerait afficherait un lab « raté »
                # là où rien n'a pu être joué.
                "recorded": a_mesure(result),
                # Les tests collectés qui n'ont PAS tourné, et le verdict en
                # un mot. `ok` reste ce qu'il était, « aucun test n'a
                # échoué », ce qui est vrai d'une suite entièrement skippée :
                # c'est `status` qui distingue une réussite d'une absence de
                # mesure, et un lecteur qui s'arrêtait à `ok` notait 0 un lab
                # que personne n'avait joué.
                "skipped": result.skipped,
                "status": (
                    "not_measured" if not a_mesure(result)
                    else "passed" if result.ok
                    else "failed"
                ),
                # `output`, `output_withheld`, `failed_checks` et `criteria` : la
                # sortie brute n'est conservée que si le lab accepte de la
                # montrer. Une épreuve (`verdict`) n'en donne aucune.
                **machine.detail_de_check(result, lab),
            },
        })
        # Le code de sortie dit la même chose que `status`, et la même chose
        # que le chemin humain : une suite qui n'a rien mesuré n'est pas un
        # succès. `result.ok` seul ne peut pas en juger, c'est tout l'objet de
        # la correction — un appelant qui lit le code de retour et un appelant
        # qui lit le JSON doivent conclure pareil.
        if not a_mesure(result) or not result.ok:
            raise typer.Exit(1)
        return
    if not a_mesure(result):
        # Ni vert ni rouge : rien n'a été mesuré, et `_run_check` l'a déjà dit
        # avec la cause. Ce qui manquait était de ne PAS enchaîner sur la
        # phrase du succès : les deux se contredisaient à l'écran, sous un
        # « 0 / 100 ». pytest sort en 0 quand tout skippe, donc `result.ok`
        # ne peut pas servir de verdict ici.
        raise typer.Exit(1)
    if result.ok:
        success(_("all_tests_passed"))
        info(_("check_tip_submit"))
        _inviter_au_premier_push(root, result)
    else:
        error(_("tests_failed"))
        _inviter_au_premier_push(root, result)
        raise typer.Exit(1)


def _inviter_au_premier_push(root: Path, result: Any) -> None:
    """L'invitation unique au premier ``push`` (services/invitation_push.py).

    Après le verdict, jamais avant ; jamais sur le chemin ``--json``, qui ne
    passe pas par ici. Elle ne change ni le verdict ni le code de sortie, et
    n'envoie rien.
    """
    from .. import __version__
    from ..services import invitation_push

    invitation = invitation_push.a_proposer(
        root, mesuree=a_mesure(result), terminal=invitation_push.terminal()
    )
    if invitation is None:
        return
    console.print()
    console.print(_("push_invite_saved"))
    console.print(_("push_invite_where"))
    if invitation.avec_login:
        console.print(_("push_invite_cmd_login"))
    console.print(_("push_invite_cmd_push"))
    console.print(_("push_invite_dry_run"))
    console.print(_("push_invite_nothing_sent"))
    invitation_push.marquer_comme_affichee(__version__)


# ── submit ────────────────────────────────────────────────────────────────────

# ── submit ────────────────────────────────────────────────────────────────────

def _dire_le_score(
    lab: LabDefinition, result: Any, score: int, max_score: int, refusee: bool
) -> None:
    """La ligne de note, et les trois cas où elle ne doit pas être celle-là.

    « Soumission enregistrée » n'est vrai que si quelque chose a été
    enregistré. Deux cas où rien ne l'est, et où l'annoncer trompait : un lab
    `validation`, qui défend un guide et ne note personne, et une exécution qui
    n'a mesuré aucun test, un `conftest.py` qui lève ou une machine
    injoignable. `check` disait déjà le premier ; `submit` l'affirmait au
    contraire.

    Le troisième cas est une épreuve REFUSÉE : la ligne se tait, parce qu'elle
    disait « Corrigez et soumettez à nouveau si besoin » devant un refus, et
    que « si besoin » est faux. Le verdict qui suit dit tout, et mieux.
    """
    if not lab.is_exercise:
        info(_("check_validation_sans_note"))
    elif not a_mesure(result):
        warn(_("submit_sans_mesure"))
    elif result.ok:
        success(_("submit_success", score=score, max_score=max_score))
    elif not refusee:
        info(_("submit_partial", passed=result.passed, total=result.total,
               score=score, max_score=max_score))


def _cle_de_la_suite(refusee: bool, machines: bool = True) -> str:
    """Le dernier mot de `submit`, et il ne félicite pas un refus.

    AUCUNE COCHE VERTE DERRIÈRE UN REFUS. La 0.7.2 refermait une épreuve
    refusée par « ✔ Tentative sauvegardée. Vous pouvez enchaîner avec
    dsoxlab run <lab>… », en vert : un débutant y lit une réussite, et
    l'invitation à enchaîner sur un autre lab est l'inverse du geste attendu.
    La tentative est bien enregistrée, ce qui se dit, mais sans la couleur du
    succès et en nommant ce qu'il reste à faire.

    Le « tape exit » ne vaut que dans le sous-shell ouvert par `dsoxlab run`,
    donc sur un runtime `shell`. Sur un runtime `vm`, l'apprenant est revenu
    sur son poste : il n'y a aucun sous-shell à fermer, et le message mentirait.

    ``machines`` : le lab tourne sur des machines provisionnées (runtime `vm`).
    Sans elles, « libérer l'infra avec dsoxlab destroy » n'a rien à libérer, et
    l'apprenant cherchait quelle infrastructure il avait montée (issue #470).
    """
    if os.environ.get("DSOXLAB_LAB_SESSION"):
        return "submit_exit_cta"
    if refusee:
        return "submit_done_refus"
    return "submit_done" if machines else "submit_done_sans_machine"


def _dire_le_verdict(
    recue: bool, bloquee: bool, pct: int, seuil: int, blocages: str = ""
) -> None:
    """Le verdict d'une épreuve, avec le VRAI motif de son refus, DIT UNE FOIS.

    Mesuré sur la VM avec 0.7.0 : une épreuve à 80 sur un seuil de 75,
    refusée sur son contrôle bloquant, affichait « 80 % du barème, SOUS le
    seuil de 75 % ». 80 n'est pas sous 75. Le message attribuait le refus au
    score, et un apprenant qui le lit cherche à gagner des points alors
    qu'aucun point ne rachète son exigence.

    C'est la faute que cette version corrige, retournée : le moteur disait
    « reçue » quand il fallait refuser, puis il a refusé en motivant faux.

    UN REFUS SE DIT UNE FOIS, et la 0.7.3 le corrige. La 0.7.0 avait ajouté
    une ligne nommant le contrôle bloquant ; la 0.7.1 en a ajouté une seconde
    pour corriger ce motif faux, sans retirer la première. Mesuré sur la VM, un
    apprenant lisait donc le refus DEUX fois, en deux formulations, et
    « corrigez-la, puis soumettez à nouveau » TROIS fois avec la ligne de
    score. Les deux lignes sont fusionnées, et ce message porte désormais le
    nom des contrôles bloquants.

    Le défaut vient de ce que les deux versions ont été mesurées séparément,
    chacune sur sa fonction, jamais sur ce que l'apprenant voit à l'écran.

    Sortie de `submit` parce que le cliquet du dépôt a refusé la commande à
    22 de complexité cognitive, et il a raison : choisir un message n'est pas
    le travail d'une commande.
    """
    if recue:
        success(_("exam_passed", pct=pct, threshold=seuil))
        return
    if not bloquee:
        error(_("exam_failed", pct=pct, threshold=seuil))
        return
    # LA RELATION ENTRE LE SCORE ET LE SEUIL SE CALCULE, elle ne se suppose
    # pas. Un refus sur contrôle bloquant arrive avec un total AU-DESSUS du
    # seuil, qui est le cas intéressant, mais aussi EN DESSOUS, et alors deux
    # choses manquent. La première écriture de ce message affirmait « ce qui
    # franchit le seuil » dans les deux cas : relevé sur la VM, elle a écrit
    # « vous obtenez 20 % du barème, ce qui franchit le seuil de 75 % ».
    #
    # C'est la troisième fois que ce piège mord, toujours de la même façon :
    # un message qui ÉNONCE une comparaison au lieu de la faire. La 0.7.0
    # disait « 80 % sous le seuil de 75 % », la 0.7.1 l'a corrigé en figeant
    # l'autre sens, et seule une lecture de la sortie l'a vu.
    cle = "exam_failed_blocking" if pct >= seuil else "exam_failed_blocking_et_score"
    error(_(cle, pct=pct, threshold=seuil, checks=blocages))


@app.command("submit", help=_("cmd_submit_help"))
def submit(
    lab_id: Annotated[str | None, typer.Argument(help=_("cmd_submit_arg"), autocompletion=_complete_lab_id)] = None,
    target: Annotated[str | None, typer.Option("--target", "-t",
        help=_("opt_check_target"))] = None,
    lab_home: LabHomeOption = None,
) -> None:
    root = _root(lab_home)
    lab = _resolve_lab(root, lab_id, _lang(root))
    _refuser_si_nettoye(root, lab)
    _dire_si_brouillon(lab)
    try:
        result, score, max_score = _run_check(root, lab, target)
    except Interrupted as exc:
        _interrompu(exc, f"dsoxlab submit {lab.id}")

    # LE VERDICT SE CALCULE AVANT LA LIGNE DE SCORE, et c'est ce qui permet de
    # la taire sur une épreuve refusée. Mesuré sur la 0.7.2 : un refus était
    # précédé d'un « Soumission enregistrée : 80/100 pts […] Corrigez et
    # soumettez à nouveau SI BESOIN ». « Si besoin » est faux devant un refus,
    # et la ligne, en bleu, amortissait le verdict qui suit.
    from ..services.lab_service import blocages_rates
    from ..services.progress_service import exam_percentage, exam_verdict

    bloques = blocages_rates(lab, result)
    verdict = exam_verdict(score, max_score, lab.exam_passing_score, bloques)
    refusee = verdict is False

    _dire_le_score(lab, result, score, max_score, refusee)

    # Un lab qui déclare un seuil est un examen blanc, et un examen rend un
    # verdict. Sans lui, un apprenant qui rendait 40/100 sur un mock RHCSA ne
    # lisait nulle part qu'il avait échoué : la note s'affichait, jamais son
    # sens. Un lab ordinaire n'en déclare pas et n'affiche donc rien.
    if verdict is not None:
        _dire_le_verdict(verdict, bool(bloques),
                         exam_percentage(score, max_score),
                         lab.exam_passing_score,
                         "\n".join(f"  {nom}" for nom in bloques))

    _proposer_la_remise(root, lab)
    # Après le lien de remise, sans le remplacer : une fois par machine, au
    # premier de check ou submit qui enregistre une tentative.
    _inviter_au_premier_push(root, result)

    set_active_lab(root, None)
    console.print()
    console.print(_(_cle_de_la_suite(refusee, machines=lab.runtime.type is not RuntimeType.SHELL)))

    # LE CODE DE SORTIE DIT LA MÊME CHOSE QUE L'ÉCRAN, et il ne le disait pas.
    # Mesuré avec 0.8.0 sur une épreuve refusée : le refus s'affichait, puis
    # `submit` sortait en 0 quand `check` sortait en 1 sur le même lab. Une CI
    # qui enchaîne `submit` ne pouvait donc conclure qu'en lisant la sortie,
    # c'est-à-dire en analysant une prose traduite (issue #349).
    #
    # Trois cas valent 1, et c'est exactement le contrat de `check` : une
    # épreuve refusée, des tests en échec sur un lab ordinaire, et une
    # exécution qui n'a RIEN mesuré — celle-là n'inscrit même pas de tentative,
    # et un appelant qui la prendrait pour un succès bâtirait sa décision sur
    # une mesure qui n'a pas eu lieu.
    if refusee or not a_mesure(result) or not result.ok:
        raise typer.Exit(1)


def _proposer_la_remise(root: Path, lab: LabDefinition) -> None:
    """Affiche le lien de remise, si ce catalogue déclare un portail.

    Trois conditions, et aucune n'est devinée : la tentative vient d'être
    **enregistrée**, le catalogue **déclare** un portail, et la preuve **tient**
    dans un fragment d'URL. Faute de portail, on ne dit rien du tout — pas
    d'avertissement, pas d'adresse par défaut, parce qu'un catalogue sans portail
    est un cas normal et non une configuration manquante.

    **Réussie ou non.** Le lien s'affiche après une tentative ratée aussi : une
    preuve atteste ce qui s'est passé, et un portail sait en faire une file de
    révision (« non validée, 3 tentatives, dernière 6/8 »). Ne montrer que les
    réussites fabriquerait une progression flatteuse, et l'export complet, lui,
    porte déjà les échecs.

    **Rien n'est envoyé.** Pas de navigateur ouvert, pas de requête, pas de nom
    résolu : l'adresse s'affiche, l'hôte est nommé à part, et l'apprenant décide.
    C'est aussi ce que le texte dit, en toutes lettres, parce qu'un lien qui
    apparaît après un test laisse spontanément croire qu'une transmission a eu
    lieu.

    Aucune de ces situations ne fait échouer `submit` : la tentative est
    enregistrée, et un défaut de portail est un défaut de catalogue.
    """
    from ..discovery.repo import read_repo_metadata
    from ..security import IdentifiantRefuse
    from ..security.urls import URLRefusee
    from ..services.evidence import (
        ChargeTropGrande,
        PreuveIntrouvable,
        construire_document,
        hote_du_portail,
        identifiant_de_catalogue,
        lien_de_remise,
    )

    try:
        repo_meta = read_repo_metadata(root)
    except Exception:  # noqa: BLE001 — un meta.yml illisible n'est pas le sujet
        return
    if repo_meta is None:
        return
    portail = repo_meta.learning.portal_url.strip()
    if not portail:
        return

    try:
        catalog_id = identifiant_de_catalogue(root, repo_meta.id)
        document = construire_document(
            root, {lab.id: lab}, catalog_id=catalog_id, lab_id=lab.id
        )
        lien = lien_de_remise(portail, document)
        hote = hote_du_portail(portail)
    except URLRefusee as refus:
        # L'adresse vient du catalogue : on dit pourquoi elle ne sert pas, sans
        # recopier la chaîne fautive, et on n'affiche aucun lien.
        warn(_("remise_portail_refuse", reason=_(refus.cle, **refus.params)))
        return
    except ChargeTropGrande as trop:
        warn(_("remise_charge_trop_grande", size=trop.taille, max=trop.limite))
        return
    except (IdentifiantRefuse, PreuveIntrouvable):
        # Un identifiant hors contrat est déjà dit par `export`, et une preuve
        # introuvable juste après l'avoir enregistrée ne peut venir que d'un lab
        # `validation`, qui n'atteste rien.
        return

    console.print()
    # `markup=False` partout : l'hôte comme le lien viennent du catalogue.
    console.print(_("remise_portail_declare"))
    console.print(f"  {hote}", markup=False)
    console.print()
    console.print(_("remise_rien_envoye"))
    # soft_wrap : une URL coupée sur deux lignes n'est plus copiable, et celle-ci
    # est longue par construction.
    console.print(lien, soft_wrap=True, markup=False)


# ── scores ────────────────────────────────────────────────────────────────────

# ── scores ────────────────────────────────────────────────────────────────────

@app.command("scores", help=_("cmd_scores_help"))
def scores(
    lab_home: LabHomeOption = None,
    section: Annotated[str | None, typer.Option("--section", "-s", help=_("opt_section"))] = None,
    lab_id: Annotated[str | None, typer.Option("--lab", "-l", help=_("opt_filter_lab"))] = None,
    top: Annotated[int, typer.Option("--top", help=_("opt_top"))] = 20,
    as_json: Annotated[bool, typer.Option("--json", help=_("opt_json"))] = False,
    vue: Annotated[bool, typer.Option("--ui", help=_("opt_scores_ui"))] = False,
) -> None:
    root = _root(lab_home)
    if vue:
        _scores_pour_interface(root, lab_id)
        return
    ctx = read_context(root)
    effective_section = section or ctx.section
    results = get_results(root, lab_id=lab_id, section=effective_section, limit=top)
    # Les seuils vivent dans le catalogue, les notes dans la base : le verdict
    # d'un examen demande les deux. On ne balaie que pour les labs affichés.
    affiches = {r["lab_id"] for r in results}
    seuils = {
        lab.id: lab.exam_passing_score
        for lab in _catalogue(root, _lang(root), quiet=as_json)
        if lab.exam_passing_score and lab.id in affiches
    }
    if as_json:
        machine.emit({
            "results": [machine.score_dict(r, seuils.get(r["lab_id"])) for r in results],
            "count": len(results),
        })
        return
    print_scores_table(results, seuils)


def _scores_pour_interface(root: Path, lab_id: str | None) -> None:
    """``scores --lab ID --ui`` : la projection filtrée, en JSON, sans autre sortie."""
    from ..services.vue_resultats import projection

    if lab_id is None:
        error(_("scores_ui_exige_lab"))
        raise typer.Exit(1)
    labs = {d.id: d for d in _catalogue(root, _lang(root), quiet=True)}
    if lab_id not in labs:
        error(_("err_lab_not_found", lab_id=texte_affichable(lab_id)))
        raise typer.Exit(1)
    machine.emit(projection(root, labs[lab_id]))


# ── export ────────────────────────────────────────────────────────────────────

@app.command("export", help=_("cmd_export_help"))
def export(
    lab_home: LabHomeOption = None,
    lab: Annotated[str | None, typer.Option(
        "--lab", help=_("opt_export_lab"), autocompletion=_complete_lab_id,
    )] = None,
    sortie: Annotated[Path | None, typer.Option(
        "--out", "-o", help=_("opt_export_out"),
    )] = None,
    force: Annotated[bool, typer.Option("--force", help=_("opt_export_force"))] = False,
    as_json: Annotated[bool, typer.Option("--json", help=_("opt_export_json"))] = False,
) -> None:
    """Les résultats en un document, entier ou réduit à un seul lab.

    Une commande à part plutôt qu'une option de ``scores``, et la raison tient
    en une phrase : ``scores`` est un **affichage**, borné à vingt lignes par
    défaut et cinquante par la base. Un export borné est pire qu'absent, parce
    que celui qui le lit croit tout avoir.

    ``--lab`` rend la **dernière tentative** enregistrée pour ce lab, dans le
    même document, avec ``count: 1``. Un second format aurait obligé chaque
    consommateur à en gérer deux, pour dire la même chose.

    ``--out`` écrit le document dans un fichier et laisse la sortie standard
    **vide** : c'est le repli universel quand le terminal ne rend pas les liens
    cliquables, quand le navigateur est sur une autre machine, ou quand un
    formateur collecte les preuves autrement. Le fichier n'est pas écrasé sans
    ``--force`` — une preuve remplacée en silence est une preuve perdue.

    ``--json`` est accepté sans rien changer : ce document est machine par
    nature, il n'a pas de forme terminal. L'option existe parce que la
    cohérence de la CLI le suggère et qu'un utilisateur la tapera.
    """
    del as_json  # accepté pour la cohérence, sans effet : voir la docstring
    from ..discovery.repo import read_repo_metadata
    from ..security import IdentifiantRefuse
    from ..services.evidence import (
        PreuveIntrouvable,
        construire_document,
        identifiant_de_catalogue,
    )

    root = _root(lab_home)
    labs = {definition.id: definition for definition in _catalogue(root, _lang(root), quiet=True)}

    if lab is not None and lab not in labs:
        # Un lab inconnu se cherche, une preuve absente se gagne : deux messages.
        error(_("err_lab_not_found", lab_id=texte_affichable(lab)))
        raise typer.Exit(1)

    try:
        repo_meta = read_repo_metadata(root)
    except Exception:  # noqa: BLE001 — un meta.yml illisible ne doit pas priver
        repo_meta = None                # l'apprenant de son propre historique

    try:
        catalog_id = identifiant_de_catalogue(root, repo_meta.id if repo_meta else None)
        document = construire_document(root, labs, catalog_id=catalog_id, lab_id=lab)
    except IdentifiantRefuse as refus:
        error(_("export_identifiant_refuse", field=refus.champ,
                reason=_(refus.cle, **refus.params)))
        # `note` et non `info` : `export` rend un document, et une erreur dure
        # doit laisser la sortie standard VIDE. Un conseil sur stdout suffit à
        # casser le `json.loads` de l'appelant.
        note(_("export_identifiant_refuse_suite"))
        raise typer.Exit(1) from None
    except PreuveIntrouvable as absence:
        error(_(absence.cle, lab_id=texte_affichable(absence.lab_id)))
        raise typer.Exit(1) from None

    if sortie is None:
        machine.emit(document)
        return

    _ecrire_preuve(sortie, document, force=force)


def _ecrire_preuve(sortie: Path, document: dict[str, Any], *, force: bool) -> None:
    """Écrit le document dans un fichier, sans surprise et sans écrasement muet.

    Trois précautions, chacune pour un accident déjà vu ailleurs :

    - **rien n'est écrasé sans ``--force``**, pas même un fichier que dsoxlab a
      écrit lui-même. Une preuve remplacée en silence est une preuve perdue, et
      l'apprenant ne s'en aperçoit qu'en la remettant ;
    - **un lien symbolique n'est jamais suivi** sans le dire. Écrire « dans »
      un lien écrit en réalité ailleurs, à un endroit que l'utilisateur n'a pas
      nommé ;
    - **l'écriture est atomique** (``utils/fichiers.py``) : un Ctrl-C ne laisse
      pas un JSON coupé au milieu d'une accolade, qui se lit comme un fichier
      valide jusqu'à ce qu'on le parse.

    La sortie standard reste vide : c'est le contrat de la sortie machine, et un
    appelant qui redirige `--out` ne veut rien voir passer dans le tube.
    """
    if sortie.is_symlink():
        error(_("export_fichier_lien", path=str(sortie)))
        raise typer.Exit(1)
    if sortie.exists() and not force:
        error(_("export_fichier_existe", path=str(sortie)))
        info(_("export_fichier_existe_suite"))
        raise typer.Exit(1)

    try:
        ecrire_atomiquement(
            sortie,
            json.dumps(document, ensure_ascii=False, indent=2) + "\n",
            mode=_mode_de_fichier(),
        )
    except OSError as exc:
        error(_("export_fichier_erreur", path=str(sortie), error=str(exc)))
        raise typer.Exit(1) from None

    # Sur stderr : un `--out` redirigé ne doit rien recevoir sur stdout, et la
    # confirmation reste utile à un humain.
    note(_("export_fichier_ecrit", path=str(sortie), count=document["count"]))


def _mode_de_fichier() -> int:
    """Les permissions d'un fichier ordinaire sur cette machine.

    `ecrire_atomiquement` passe par `tempfile.mkstemp`, qui crée en `0600` —
    juste pour un `ssh_config`, trop pour une preuve. Ce document ne porte aucun
    secret (c'est l'invariant de son contrat), et un formateur doit pouvoir le
    lire sans commencer par un `chmod`.

    L'umask est lu en le reposant aussitôt : POSIX n'offre pas de lecture seule,
    et c'est ce que fait n'importe quelle création de fichier. On rend donc ce
    que `open()` aurait produit, ni plus permissif ni moins.
    """
    umask = os.umask(0o022)
    os.umask(umask)
    return 0o666 & ~umask


# ── progress ──────────────────────────────────────────────────────────────────

@app.command("progress", help=_("cmd_progress_help"))
def progress(
    lab_home: LabHomeOption = None,
    section: Annotated[str | None, typer.Option("--section", "-s", help=_("opt_section"))] = None,
    level: Annotated[str | None, typer.Option("--level", "-l", help=_("opt_level"))] = None,
    as_json: Annotated[bool, typer.Option("--json", help=_("opt_json"))] = False,
) -> None:
    root = _root(lab_home)
    ctx = read_context(root)
    lang = _lang(root)

    effective_section = section or ctx.section
    effective_level = level or ctx.level

    labs = _catalogue(root, lang, quiet=as_json)
    # Un lab `validation` défend un guide publié et ne note personne : le
    # compter dans une progression fabrique un dénominateur que rien ne peut
    # atteindre. `next` l'écartait déjà ; le contrat l'annonçait pour toute la
    # progression, et c'est ici que la promesse manquait.
    #
    # Un brouillon non plus (`is_offered`, 0.9.3) : il n'est pas encore proposé
    # à l'apprenant, et le compter fabriquerait un dénominateur qu'il ne voit
    # pas dans `list-labs`.
    labs = [lab for lab in labs if lab.is_offered]
    if effective_section:
        labs = [lab for lab in labs if lab.section == effective_section]
    if effective_level:
        labs = [lab for lab in labs if lab.level == effective_level]

    # Sort by bloc then bloc_order for a coherent display
    labs = sorted(labs, key=lambda lab: (lab.bloc, lab.bloc_order, lab.id))

    lab_ids = [lab.id for lab in labs]
    scores_data = get_best_scores(root, lab_ids)
    # La règle de réussite commune (issue #444) : une note ne suffit pas à
    # compter un lab comme validé.
    from ..sessions.store import get_lab_outcomes

    reussis = get_lab_outcomes(root, {lab.id: lab.exam_passing_score for lab in labs})
    if as_json:
        _emettre_progression(labs, scores_data, reussis)
        return
    # LES ÉPREUVES REMPORTÉES, et non simplement tentées. Sans ce relevé,
    # `progress` déclarait une épreuve validée dès qu'une note existait, même
    # un zéro, pendant que `submit` la refusait sur son contrôle bloquant.
    from ..sessions.store import get_exam_outcomes

    seuils = {
        lab.id: lab.exam_passing_score
        for lab in labs
        if lab.exam_passing_score
    }
    print_progress_table(labs, scores_data, get_exam_outcomes(root, seuils), reussis)


def _emettre_progression(
    labs: list[LabDefinition],
    scores: dict[str, tuple[int, int]],
    reussis: dict[str, bool],
) -> None:
    """La progression en JSON : `attempted` compte les labs notés, `passed` les
    labs réussis (issue #444), qui ne sont pas les mêmes."""
    faits = [lab.id for lab in labs if lab.id in scores]
    machine.emit({
        "labs": [machine.lab_dict(lab, scores.get(lab.id)) for lab in labs],
        "summary": {
            "total": len(labs),
            "attempted": len(faits),
            "passed": sum(1 for i in faits if reussis.get(i, False)),
            "points": sum(scores[i][0] for i in faits),
            "max_points": sum(scores[i][1] for i in faits),
        },
    })


# ── next ──────────────────────────────────────────────────────────────────────

def _dire_qu_il_n_y_a_pas_de_suite(
    labs: list[LabDefinition], catalogue: list[LabDefinition], ctx: ActiveContext,
) -> None:
    """Le message de `next` quand aucun lab n'est à proposer.

    Trois cas, qui appellent trois gestes différents.
    """
    if labs:
        success(_("next_all_done"))
        return
    # « Tout est fait » sur un catalogue vide serait une félicitation
    # mensongère, et c'est le cas qu'on rencontre juste après une
    # installation qui a échoué.
    #
    # Un catalogue plein que le contexte actif vide entièrement n'est pas un
    # catalogue vide : le dire envoyait l'apprenant chercher une installation
    # cassée, alors que `use --reset` suffit. Trouvé par le test de livraison
    # le 2026-12-02.
    if catalogue and (ctx.section or ctx.level):
        error(_("next_contexte_vide", label=texte_affichable(ctx.label())))
    else:
        error(_("next_catalogue_vide"))
    raise typer.Exit(1)


@app.command("next", help=_("cmd_next_help"))
def next_lab(
    lab_home: LabHomeOption = None,
    as_json: Annotated[bool, typer.Option("--json", help=_("opt_json"))] = False,
) -> None:
    root = _root(lab_home)
    ctx = read_context(root)
    lang = _lang(root)

    # Pas de garde-fou sur l'absence de contexte, et c'est un retrait : il
    # refusait un cas qui fonctionne. `next_pending_lab` trie par (bloc, type,
    # ordre déclaré), c'est-à-dire l'ordre pédagogique du `meta.yml`, qui ne
    # dépend d'aucune section active ; les deux filtres ci-dessous sont déjà
    # conditionnels. Sans contexte, `next` propose donc le premier lab non fait
    # du catalogue entier, ce qui est exactement la question posée.
    #
    # Le défaut se voyait en jouant le parcours : `catalog add` affiche
    # « dsoxlab next » parmi les deux gestes suivants, et `next` sortait en 1.
    # Un brouillon n'est l'étape suivante de personne, ni un lab « restant ».
    catalogue = [lab for lab in _catalogue(root, lang, quiet=as_json) if not lab.is_draft]
    labs = catalogue
    if ctx.section:
        labs = [lab for lab in labs if lab.section == ctx.section]
    if ctx.level:
        labs = [lab for lab in labs if lab.level == ctx.level]

    scores_data = get_best_scores(root, [lab.id for lab in labs])

    upcoming = next_pending_lab(labs, scores_data)
    if as_json:
        # `next` et `all_done` disent deux choses différentes : un contexte
        # sans lab du tout rendrait aussi `next: null`, et l'appelant fêterait
        # une section terminée qui est en fait vide.
        machine.emit({
            "context": {"section": ctx.section, "level": ctx.level or None},
            "next": None if upcoming is None
            else machine.lab_dict(upcoming, scores_data.get(upcoming.id)),
            "all_done": upcoming is None and bool(labs),
            # `is_exercise` : un lab `validation` ne recevra jamais de
            # résultat, donc le compter comme « restant » annonce un travail
            # qui ne s'achèvera pas. `next` ne le propose déjà pas.
            "remaining": sum(
                1 for lab in labs
                if lab.is_exercise and lab.id not in scores_data
            ),
        })
        return
    if upcoming is None:
        _dire_qu_il_n_y_a_pas_de_suite(labs, catalogue, ctx)
        return
    success(_("next_suggestion", lab_id=texte_affichable(upcoming.id),
                title=texte_affichable(upcoming.title)))


# ── reset ─────────────────────────────────────────────────────────────────────

@app.command("reset", help=_("cmd_reset_help"))
def reset(
    ctx: typer.Context,
    lab_id: Annotated[str, typer.Argument(help=_("cmd_reset_arg"), autocompletion=_complete_lab_id)],
    target: Annotated[str | None, typer.Option("--target", "-t",
        help=_("opt_run_target"))] = None,
    lab_home: LabHomeOption = None,
    yes: Annotated[bool, typer.Option("--yes", "-y", help=_("opt_yes"))] = False,
) -> None:
    root = _root(lab_home)
    lang = _lang(root)
    lab = _lab_a_jouer(root, lab_id, lang)

    # `reset` fait « clean + redémarrage » : il emporte donc STRICTEMENT PLUS
    # que `clean`, qui demande confirmation. Ne rien demander ici effaçait le
    # travail en cours de l'apprenant sans un mot, et l'asymétrie allait dans
    # le mauvais sens.
    if not yes:
        _confirmer("confirm_reset", lab_id=texte_affichable(lab.id))

    # Après la confirmation, jamais avant : tenir le verrou pendant qu'on
    # attend une réponse au clavier bloquerait l'autre terminal sur une
    # question que personne ne voit.
    ctx.call_on_close(_verrou(root, "reset").release)
    from ..services import reprise

    try:
        reprise.invalider(root)
    except OSError as exc:
        error(_("resume_marker_error", detail=str(exc)))
        raise typer.Exit(2) from None
    info(_("resetting", lab_id=texte_affichable(lab.id)))

    # LES SERVICES FONT PARTIE DE L'ÉTAT DU LAB, et `reset` les laissait
    # tourner. Sa docstring le décrit comme « clean + start » ; `clean` arrête
    # les conteneurs déclarés, lui ne les touchait pas. Sur un lab à services,
    # un apprenant qui remet tout à zéro repartait donc d'une base de données
    # qu'il avait lui-même peuplée au tour précédent, et son lab « neuf » ne
    # ressemblait pas à un premier `run` (issue #351).
    #
    # Arrêt PUIS redémarrage, dans cet ordre et avant la préparation : le
    # conteneur est recréé, donc neuf, et ses `post_start` rejoués. S'arrêter à
    # l'arrêt laisserait le `setup.yaml` du lab parler à un service absent,
    # alors qu'il le trouvait debout jusqu'ici.
    _stop_services(lab, root)
    _ensure_services(lab, root)

    try:
        if lab.runtime.type.value in ("vm", "kvm", "incus"):
            _run_ansible_with_progress(
                lab.path / "cleanup.yaml",
                lambda cb: reset_lab(lab, target_name=target, on_event=cb),
            )
        else:
            reset_lab(lab, target_name=target)
        reset_hints(root, lab.id)
        # `reset` repart d'un lab neuf : c'est un nouveau départ, qui efface
        # aussi la marque d'un `clean` antérieur. Sans lui, `clean` puis
        # `reset` laissait `check` refuser un lab pourtant prêt.
        from ..services.lab_state import enregistrer_depart

        enregistrer_depart(root, lab)
        # Le lab repart neuf ET préparé, comme après `run` : il redevient donc à
        # reprendre. Sans cette marque, l'espace de formation lisait un lab actif
        # sans préparation, et refusait `s`, `r` et `x` : il ne restait que
        # `dsoxlab clean` en ligne de commande (issue #469). La marque n'est posée
        # qu'ici, après un reset réussi : un échec part plus bas, sans elle.
        set_active_lab(root, lab.id)
        try:
            reprise.enregistrer(root, lab, target)
        except (OSError, RuntimeError) as exc:
            warn(_("resume_marker_error", detail=str(exc)))
        success(_("lab_reset"))
    except Interrupted as exc:
        _interrompu(exc, f"dsoxlab reset {lab.id}")
    except RuntimeError as exc:
        error(str(exc))
        raise typer.Exit(2) from None


# ── clean ─────────────────────────────────────────────────────────────────────

@app.command("clean", help=_("cmd_clean_help"))
def clean(
    ctx: typer.Context,
    lab_id: Annotated[str, typer.Argument(help=_("cmd_clean_arg"), autocompletion=_complete_lab_id)],
    target: Annotated[str | None, typer.Option("--target", "-t",
        help=_("opt_run_target"))] = None,
    lab_home: LabHomeOption = None,
    yes: Annotated[bool, typer.Option("--yes", "-y", help=_("opt_yes"))] = False,
) -> None:
    root = _root(lab_home)
    lang = _lang(root)
    lab = _lab_a_jouer(root, lab_id, lang)

    if not yes:
        _confirmer("confirm_clean", lab_id=texte_affichable(lab.id))

    # Après la confirmation, jamais avant : tenir le verrou pendant qu'on
    # attend une réponse au clavier bloquerait l'autre terminal sur une
    # question que personne ne voit.
    ctx.call_on_close(_verrou(root, "clean").release)
    from ..services import reprise

    try:
        reprise.invalider(root)
    except OSError as exc:
        error(_("resume_marker_error", detail=str(exc)))
        raise typer.Exit(2) from None
    info(_("cleaning", lab_id=texte_affichable(lab.id)))
    try:
        if lab.runtime.type.value in ("vm", "kvm", "incus"):
            _run_ansible_with_progress(
                lab.path / "cleanup.yaml",
                lambda cb: clean_lab(lab, target_name=target, on_event=cb),
            )
        else:
            clean_lab(lab, target_name=target)
        _stop_services(lab, root)
        from ..services.lab_state import marquer_nettoye

        marquer_nettoye(root, lab.id)
        success(_("clean_done"))
    except Interrupted as exc:
        _interrompu(exc, f"dsoxlab clean {lab.id}")
    except RuntimeError as exc:
        error(str(exc))
        raise typer.Exit(2) from None


# ── validate-structure ────────────────────────────────────────────────────────
