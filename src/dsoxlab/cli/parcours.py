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

import logging
import os
import subprocess
import webbrowser
from pathlib import Path
from typing import Annotated

import typer

from ..config import (
    course_pos_de,
    set_active_lab,
    set_course_pos,
)
from ..i18n import _
from ..infra.inventory import InfraNotProvisioned
from ..interrupt import (
    Interrupted,
    Stage,
)
from ..models import (
    CourseManifest,
    LabDefinition,
)
from ..reporting import (
    console,
    error,
    info,
    machine,
    paged,
    print_course_end,
    print_course_section,
    print_course_toc,
    print_lab_challenge,
    print_lab_course,
    print_lab_welcome,
    success,
    warn,
)
from ..runtimes.base import SessionSpec
from ..security.terminal import texte_affichable
from ..security.urls import URLRefusee
from ..services import (
    guide_url,
    immersive,
    open_lab_session,
    reprise,
    run_lab,
)
from ._barres import (
    _run_ansible_with_progress,
)
from ._commun import (
    LabHomeOption,
    NoPagerOption,
    _complete_lab_id,
    _dire_si_brouillon,
    _ensure_services,
    _interrompu,
    _invalider_la_reprise,
    _lab_a_jouer,
    _lang,
    _read_repo,
    _resolve_lab,
    _root,
    _verrou,
)
from ._socle import app

logger = logging.getLogger(__name__)



# ── run ───────────────────────────────────────────────────────────────────────

def _monter_les_hotes_optionnels(
    root: Path, lab: LabDefinition, target: str | None
) -> None:
    """Monte les hôtes optionnels que ce lab cite et qui ne répondent pas (issue #365).

    Un hôte optionnel n'existe que pour les labs qui le citent, par
    ``targets[].host`` ou ``roles`` : c'est donc au lancement du lab qu'il se
    monte. Rien ne change pour un lab qui n'en cite aucun, c'est-à-dire pour
    tous les labs d'avant la 0.9.0 : ``run`` n'y provisionne toujours rien.

    On provisionne TOUS les hôtes du lab, communs compris, comme ``start`` :
    ``provisionner`` reprend sans rien recréer ce qui existe déjà. Appelé sous
    le verrou de ``run``, puisque ``provisionner`` n'en prend aucun.

    Appelé HORS du ``try`` de ``run`` : ``typer.Exit`` est un RuntimeError, et
    le ``except RuntimeError`` réécrirait en 2 le code que ``provisionner`` a
    choisi (8 pour des hôtes muets, 11 pour un socle en échec).
    """
    from ..runtimes.vm import TargetNotResolved, resoudre_target

    if lab.runtime.type.value not in ("vm", "kvm", "incus"):
        return
    repo_meta = _read_repo(root)
    if repo_meta is None or not repo_meta.infra.optional_hosts:
        return
    try:
        hotes = resoudre_target(lab, target).hosts()
    except TargetNotResolved:
        # `run_lab` lèvera avec son message, qui nomme les targets disponibles.
        return
    optionnels = {h.name for h in repo_meta.infra.optional_hosts}
    if not optionnels.intersection(hotes):
        return
    from .demarrage import _hotes_a_monter
    from .infrastructure import provisionner

    a_monter = _hotes_a_monter(root, hotes)
    if not a_monter:
        return
    info(_("run_optional_hosts", hosts=", ".join(sorted(a_monter))))
    provisionner(root, host=hotes)


def _refuser_les_cibles_non_montees(
    root: Path, lab: LabDefinition, target: str | None
) -> None:
    """Arrête ``run`` avant tout playbook si une machine que le lab vise n'est pas montée (issue #380).

    Un catalogue peut être monté en partie : ``provision --host`` d'une seule
    machine, ou une RAM qui ne suffit pas pour toutes. ``provision`` affiche
    pourtant l'adresse de chaque machine déclarée, et ``run`` envoyait alors
    Ansible vers une adresse vide : l'apprenant lisait une erreur SSH dans une
    tâche du lab, que rien ne reliait à une machine absente (blog-roadmap#186,
    reproduit le 2026-11-16).

    Seules les machines COMMUNES sont en cause : les optionnelles ont déjà été
    montées par :func:`_monter_les_hotes_optionnels`. Un state illisible ne
    refuse rien (on ne sait pas), et un state vide est le cas de
    ``infra_not_provisioned``, que ``run_lab`` dit déjà.
    """
    from ..infra.terraform import hotes_au_state
    from ..runtimes.vm import TargetNotResolved, resoudre_target

    if lab.runtime.type.value not in ("vm", "kvm", "incus"):
        return
    repo_meta = _read_repo(root)
    if repo_meta is None:
        return
    try:
        hotes = resoudre_target(lab, target).hosts()
    except TargetNotResolved:
        return
    presents = hotes_au_state(repo_meta)
    if not presents:
        return
    absents = sorted(h for h in hotes if h not in presents)
    if not absents:
        return
    commande = "dsoxlab provision " + " ".join(f"--host {h}" for h in absents)
    error(_("run_cible_non_montee", hosts=", ".join(absents), command=commande))
    raise typer.Exit(2)


def _refuser_les_machines_d_un_autre_clone(
    root: Path, lab: LabDefinition, target: str | None
) -> None:
    """Arrête ``run`` avant tout playbook si une machine du lab vient d'un autre clone (#486).

    Deux clones d'un même catalogue partagent le state. Le second réutilisait la
    machine montée par le premier, qui porte la clé SSH du premier : Ansible
    échouait en ``Permission denied``, sans rien qui nomme la cause. La
    provenance (#345) la connaît, et le message donne les deux gestes possibles.
    """
    from ..runtimes.vm import TargetNotResolved, resoudre_target
    from ..services.provenance import machines_d_un_autre_clone

    if lab.runtime.type.value not in ("vm", "kvm", "incus"):
        return
    repo_meta = _read_repo(root)
    if repo_meta is None:
        return
    try:
        hotes = resoudre_target(lab, target).hosts()
    except TargetNotResolved:
        return
    etrangeres = machines_d_un_autre_clone(repo_meta, hotes)
    if not etrangeres:
        return
    for origine in etrangeres:
        error(_(
            "run_machine_autre_clone",
            host=origine.resource, source=origine.catalog_path, here=str(root),
        ))
    source = etrangeres[0].catalog_path
    info(_("run_machine_autre_clone_gestes", source=source, lab_id=lab.id))
    raise typer.Exit(2)


def _immersif_ou_refus(lab: LabDefinition) -> str:
    """Le binaire Zellij à utiliser, ou la sortie en erreur avant tout setup."""
    try:
        return immersive.verifier_lab(lab)
    except RuntimeError as exc:
        error(str(exc))
        raise typer.Exit(2) from None


def _noter_la_preparation(root: Path, lab: LabDefinition, target: str | None) -> None:
    """Le lab est prêt : le rendre actif et garder de quoi le reprendre."""
    set_active_lab(root, lab.id)
    try:
        reprise.enregistrer(root, lab, target)
    except (OSError, RuntimeError) as exc:
        # La préparation a réussi : une trace de reprise qu'on ne peut pas
        # écrire ne doit pas faire perdre la session de travail.
        warn(_("resume_marker_error", detail=str(exc)))


def _annoncer_le_lab_pret(lab: LabDefinition, target: str | None) -> None:
    """Dire où l'on atterrit vraiment, selon le runtime et le type de session."""
    ident = texte_affichable(lab.id)
    if lab.runtime.type.value not in ("vm", "kvm", "incus"):
        success(_("lab_ready", lab_id=ident, workdir=texte_affichable(lab.runtime.workdir)))
    elif lab.runtime.session == "local":
        success(_("lab_ready_local", lab_id=ident))
    else:
        resolved = lab.runtime.target(target)
        success(_("lab_ready_target", lab_id=ident, host=resolved.host if resolved else "?"))


@app.command("run", help=_("cmd_run_help"))
def run(
    lab_id: Annotated[str, typer.Argument(help=_("cmd_run_arg"), autocompletion=_complete_lab_id)],
    target: Annotated[str | None, typer.Option("--target", "-t",
        help=_("opt_run_target"))] = None,
    lab_home: LabHomeOption = None,
    mode_immersif: Annotated[bool, typer.Option("--immersive",
        help=_("opt_run_immersive"))] = False,
) -> None:
    root = _root(lab_home)
    lang = _lang(root)
    lab = _lab_a_jouer(root, lab_id, lang)
    _dire_si_brouillon(lab)
    zellij = _immersif_ou_refus(lab) if mode_immersif else None

    info(_("lab_starting", lab_id=texte_affichable(lab.id),
           runtime=lab.runtime.type.value))
    # Le verrou ne couvre QUE la phase qui écrit : services, playbook de setup,
    # contexte. Il est rendu avant la session interactive, sinon le `dsoxlab
    # check` que l'apprenant tape dans ce sous-shell serait refusé par sa
    # propre session, blocage que personne ne comprendrait.
    with _verrou(root, "run"):
        _invalider_la_reprise(root)
        _ensure_services(lab, root)
        _monter_les_hotes_optionnels(root, lab, target)
        _refuser_les_cibles_non_montees(root, lab, target)
        _refuser_les_machines_d_un_autre_clone(root, lab, target)
        try:
            if lab.runtime.type.value in ("vm", "kvm", "incus"):
                _run_ansible_with_progress(
                    lab.path / "setup.yaml",
                    lambda cb: run_lab(lab, target_name=target, on_event=cb, root=root),
                )
            else:
                run_lab(lab, target_name=target, root=root)
        except Interrupted as exc:
            _interrompu(exc, f"dsoxlab run {lab.id}")
        except InfraNotProvisioned:
            # Avant le except RuntimeError : InfraNotProvisioned en hérite, et
            # mérite la phrase actionnable plutôt que son message technique.
            error(_("infra_not_provisioned"))
            raise typer.Exit(2) from None
        except RuntimeError as exc:
            error(str(exc))
            raise typer.Exit(2) from None

        _noter_la_preparation(root, lab, target)
    # Dire où l'on atterrit vraiment. Le message historique annonçait
    # « challenge/work/ » quel que soit le runtime : faux pour tout lab vm,
    # qui ouvre une session SSH ou, désormais, un shell à la racine du dépôt.
    _annoncer_le_lab_pret(lab, target)
    # La session SSH s'ouvre sur un hôte dépourvu de dsoxlab : une fois dedans,
    # l'apprenant ne peut plus afficher sa mission. On la lui met sous les yeux
    # avant d'entrer, elle reste dans le défilement du terminal.
    if zellij is None:
        if lab.runtime.type.value in ("vm", "kvm", "incus") and lab.runtime.session != "local":
            print_lab_challenge(lab, lang=lang)
        print_lab_welcome(lab)

    try:
        if zellij is None:
            open_lab_session(lab)   # bloquant : sous-shell interactif
        else:
            immersive.ouvrir(zellij, root, lab, target)
    except Interrupted as exc:
        _interrompu(exc, f"dsoxlab run {lab.id}")
    except RuntimeError as exc:
        error(str(exc))
        raise typer.Exit(2) from None

    # Retour au shell parent : on garde active_lab posé pour que
    # ``dsoxlab check`` et ``dsoxlab submit`` (sans argument) sachent
    # quel lab valider. L'active_lab est libéré au submit (cf. cmd
    # submit) ou écrasé par un prochain ``dsoxlab run <autre_lab>``.
    # En session locale, on n'a jamais quitté son répertoire : annoncer un
    # « retour » n'aurait aucun sens. Ce qui compte alors, c'est que le travail
    # reste là et que check puisse être relancé.
    if lab.runtime.session == "local":
        success(_("lab_session_ended_local", lab_id=texte_affichable(lab.id)))
    else:
        success(_("lab_session_ended", lab_id=texte_affichable(lab.id)))




def _session_a_reprendre(root: Path, lab: LabDefinition, target: str | None) -> SessionSpec:
    """La session à rouvrir, sans rien préparer : ce qui manque est une erreur, pas un geste."""
    from ..models.runtime import RuntimeType
    from ..runtimes.shell import ShellRuntime
    from ..runtimes.vm import VmRuntime, resoudre_target
    from .demarrage import _hotes_a_monter

    if lab.runtime.type == RuntimeType.SHELL:
        spec = ShellRuntime().session_spec(lab)
    else:
        selected = resoudre_target(lab, target)
        missing = _hotes_a_monter(root, selected.hosts())
        if missing:
            raise RuntimeError(_("resume_hosts_unavailable", hosts=", ".join(missing)))
        spec = VmRuntime().session_spec(lab, target_name=selected.name)
    if spec.cwd is not None and not spec.cwd.is_dir():
        raise RuntimeError(_("resume_missing_workdir"))
    return spec


@app.command("resume", help=_("cmd_resume_help"))
def resume(
    lab_id: Annotated[str | None, typer.Argument(
        help=_("arg_lab_id_optionnel"), autocompletion=_complete_lab_id,
    )] = None,
    lab_home: LabHomeOption = None,
    mode_immersif: Annotated[bool, typer.Option(
        "--immersive", help=_("opt_run_immersive"),
    )] = False,
) -> None:
    """Reconnect to the last prepared environment without preparing anything."""
    root = _root(lab_home)
    lang = _lang(root)
    with _verrou(root, "resume"):
        try:
            preparation = reprise.lire(root)
            if lab_id is not None and lab_id != preparation.lab:
                raise RuntimeError(_("resume_no_preparation"))
        except RuntimeError as exc:
            error(str(exc))
            raise typer.Exit(2) from None

        lab = _lab_a_jouer(root, preparation.lab, lang)
        _dire_si_brouillon(lab)
        try:
            reprise.verifier(root, lab, preparation)
            zellij = immersive.verifier_lab(lab) if mode_immersif else None
            spec = _session_a_reprendre(root, lab, preparation.target)
        except (RuntimeError, OSError) as exc:
            error(str(exc))
            raise typer.Exit(2) from None

    # Release the catalog lock before the interactive session: check must
    # remain usable. Unlike run, never create a missing work directory.
    info(_("resume_opening", lab_id=texte_affichable(lab.id)))
    try:
        if zellij is not None:
            immersive.ouvrir(zellij, root, lab, preparation.target)
        else:
            print_lab_challenge(lab, lang=lang)
            env = {**os.environ, **spec.env}
            if preparation.target is not None:
                env["DSOXLAB_TARGET"] = preparation.target
            else:
                env.pop("DSOXLAB_TARGET", None)
            result = subprocess.run(spec.command, cwd=spec.cwd, env=env, check=False)
            if result.returncode:
                error(_("resume_session_failed", code=result.returncode))
                raise typer.Exit(2)
    except KeyboardInterrupt:
        _interrompu(Interrupted(Stage.SESSION), "dsoxlab resume")
    except Interrupted as exc:
        _interrompu(exc, "dsoxlab resume")
    except (RuntimeError, OSError) as exc:
        error(str(exc))
        raise typer.Exit(2) from None


# ── course ───────────────────────────────────────────────────────────────────

# ── course ───────────────────────────────────────────────────────────────────

@app.command("course", help=_("cmd_course_help"))
def course(
    lab_id: Annotated[str | None, typer.Argument(help=_("cmd_course_arg"), autocompletion=_complete_lab_id)] = None,
    section: Annotated[str | None, typer.Option("--section", "-s", help=_("cmd_course_opt_section"))] = None,
    next_section: Annotated[bool, typer.Option("--next", "-n", help=_("cmd_course_opt_next"))] = False,
    prev_section: Annotated[bool, typer.Option("--prev", "-p", help=_("cmd_course_opt_prev"))] = False,
    tout: Annotated[bool, typer.Option("--all", help=_("cmd_course_opt_all"))] = False,
    brouillons: Annotated[bool, typer.Option("--drafts", help=_("opt_course_drafts"))] = False,
    as_json: Annotated[bool, typer.Option("--json", help=_("opt_course_json"))] = False,
    no_pager: NoPagerOption = False,
    lab_home: LabHomeOption = None,
) -> None:
    root = _root(lab_home)
    lang = _lang(root)
    lab = _resolve_lab(root, lab_id, lang)
    if lab.is_draft:
        # Un cours de brouillon n'est pas prêt à être lu par un apprenant.
        # L'auteur, lui, le relit en le demandant.
        if not brouillons:
            error(_("course_brouillon", lab_id=texte_affichable(lab.id)))
            raise typer.Exit(1)
        _dire_si_brouillon(lab)


    # Tout le cours par défaut : un cours fait d'exercices se lit d'un trait,
    # chacun s'appuie sur le précédent, et le servir section par section
    # obligeait à relancer la commande onze fois (issue #396, 2026-11-19). Le
    # découpage n'intervient que si l'apprenant le demande. `--all` reste
    # accepté pour ne casser aucun script, mais il est désormais le défaut.
    if as_json:
        _cours_en_json(root, lab, lang, section, next_section, prev_section, tout)
        return

    decoupe_demande = bool(section) or next_section or prev_section
    manifest = _manifeste_du_cours(lab, lang, tout=tout or not decoupe_demande)
    if manifest is None:
        # Soit le cours entier (le défaut, ou `--all`), soit les documents ne
        # portent aucun titre exploitable : 3 labs sur 310.
        with paged(enabled=not no_pager):
            print_lab_course(lab, lang=lang)
        return

    total = len(manifest.sections)
    # La position de CE lab, et non celle d'un autre cours : voir
    # `course_pos_de`.
    current_pos = course_pos_de(root, lab.id)

    if _sommaire_a_afficher(current_pos, total, section, next_section, prev_section):
        # Jamais commencé → sommaire + section 1, paginés ensemble : les
        # séparer ferait défiler le sommaire hors de l'écran.
        with paged(enabled=not no_pager):
            print_course_toc(lab, manifest)
            _show_course_section(root, lab, manifest, 1)
        return

    cible = _position_visee(
        manifest, current_pos, section, next_section=next_section,
        prev_section=prev_section,
    )
    if cible is None:
        error(_("course_section_not_found", name=texte_affichable(section or ""),
                id=texte_affichable(lab.id)))
        raise typer.Exit(1)

    if cible > total:
        set_course_pos(root, lab.id, total)
        print_course_end(lab, manifest)
        return

    with paged(enabled=not no_pager):
        _show_course_section(root, lab, manifest, cible)


def _guide_valide(lab: LabDefinition) -> str | None:
    """L'adresse du guide, validée par le moteur, ou ``None``."""
    try:
        return guide_url(lab)
    except URLRefusee:
        return None


def _cours_en_json(
    root: Path, lab: LabDefinition, lang: str, section: str | None,
    suivante: bool, precedente: bool, tout: bool,
) -> None:
    """Le cours pour un afficheur qui met le Markdown en forme lui-même.

    Sans option, la section où l'on s'est arrêté (ou la première) quand l'auteur
    a découpé le cours dans un `course.yaml` ; le cours entier sinon, ou avec ``--all``. ``sections`` porte le
    sommaire dans les deux cas. La position n'est mémorisée que par une section
    servie, comme pour l'affichage.
    """
    from ..reporting.console import markdown_de_la_section, markdown_du_cours

    # Seul un `course.yaml` écrit par l'auteur découpe : le découpage déduit des
    # titres donnerait une première page d'introduction et rien d'autre.
    manifeste = CourseManifest.load(lab.path, lang=lang)
    sommaire = [] if manifeste is None else [
        {"id": s.id, "title": s.title} for s in manifeste.sections
    ]
    document: dict[str, object] = {
        "schema": 1, "kind": "course", "lab": lab.id, "lang": lang,
        "title": lab.title, "doc_url": _guide_valide(lab),
        "sections": sommaire, "section": None,
    }
    if manifeste is None or tout:
        document["markdown"] = markdown_du_cours(lab, lang)
        machine.emit(document)
        return
    total = len(manifeste.sections)
    visee = _position_visee(
        manifeste, course_pos_de(root, lab.id), section,
        next_section=suivante, prev_section=precedente,
    )
    if visee is None:
        error(_("course_section_not_found", name=texte_affichable(section or ""),
                id=texte_affichable(lab.id)))
        raise typer.Exit(1)
    # Au-delà de la fin on reste sur la dernière : un afficheur n'a pas de page
    # de félicitations à montrer.
    visee = min(max(visee, 1), total)
    set_course_pos(root, lab.id, visee)
    courante = manifeste.sections[visee - 1]
    document["section"] = {
        "id": courante.id, "title": courante.title, "position": visee, "total": total,
    }
    document["markdown"] = markdown_de_la_section(lab, courante)
    machine.emit(document)


def _manifeste_du_cours(
    lab: LabDefinition, lang: str, *, tout: bool
) -> CourseManifest | None:
    """Le découpage du cours : déclaré, déduit, ou aucun.

    ``course.yaml`` garde la priorité partout où il existe. Il n'existe nulle
    part aujourd'hui (mesuré le 2026-10-16 : 0 sur les 310 labs des cinq
    catalogues), donc le découpage déduit des titres est le chemin NORMAL, et
    non un repli.
    """
    if tout:
        return None
    declare = CourseManifest.load(lab.path, lang=lang)
    if declare is not None:
        return declare
    from ..services.course_service import manifeste_automatique

    return manifeste_automatique(lab.path, lab.title, lang=lang)


def _sommaire_a_afficher(
    position: int, total: int, section: str | None, suivant: bool, precedent: bool
) -> bool:
    """Faut-il ouvrir sur le sommaire ?

    Seulement au premier passage, et seulement si l'apprenant n'a rien demandé
    de précis : une position hors bornes vient d'un cours qui a changé de
    découpage, et repartir du sommaire est alors le geste utile.
    """
    if section is not None or suivant or precedent:
        return False
    return not position or not (1 <= position <= total)


def _position_visee(
    manifest: CourseManifest,
    position: int,
    section: str | None,
    *,
    next_section: bool,
    prev_section: bool,
) -> int | None:
    """La section à afficher, en rang 1-based, ou ``None`` si introuvable.

    Extraite de ``course`` parce qu'elle en portait l'essentiel des branches, et
    qu'une décision se teste mieux qu'un affichage. Une position **au-delà** du
    total est rendue telle quelle : c'est l'appelant qui en fait une fin de
    cours.
    """
    if next_section:
        return (position or 0) + 1
    if prev_section:
        return max(1, (position or 1) - 1)
    if section is not None:
        trouvee = manifest.resolve_section(section)
        if trouvee is None:
            return None
        return next(
            (i + 1 for i, s in enumerate(manifest.sections) if s.id == trouvee.id), 1
        )
    return position if 1 <= position <= len(manifest.sections) else 1


def _show_course_section(
    root: Path, lab: LabDefinition, manifest: CourseManifest, pos: int
) -> None:
    """Mémorise la position atteinte puis affiche la section correspondante."""
    total = len(manifest.sections)
    set_course_pos(root, lab.id, pos)
    print_course_section(lab, manifest.sections[pos - 1], pos=pos, total=total)


# ── challenge ─────────────────────────────────────────────────────────────────

# ── challenge ─────────────────────────────────────────────────────────────────

@app.command("challenge", help=_("cmd_challenge_help"))
def challenge_cmd(
    lab_id: Annotated[str | None, typer.Argument(help=_("cmd_challenge_arg"), autocompletion=_complete_lab_id)] = None,
    as_json: Annotated[bool, typer.Option("--json", help=_("opt_challenge_json"))] = False,
    no_pager: NoPagerOption = False,
    lab_home: LabHomeOption = None,
) -> None:
    root = _root(lab_home)
    lang = _lang(root)
    lab = _resolve_lab(root, lab_id, lang)
    if as_json:
        from ..reporting.console import markdown_du_challenge

        machine.emit({
            "schema": 1, "kind": "challenge", "lab": lab.id, "lang": lang,
            "title": lab.title, "doc_url": _guide_valide(lab),
            "markdown": markdown_du_challenge(lab, lang),
        })
        return
    with paged(enabled=not no_pager):
        print_lab_challenge(lab, lang=lang)


# ── guide ─────────────────────────────────────────────────────────────────────

@app.command("guide", help=_("cmd_guide_help"))
def guide(
    lab_id: Annotated[str | None, typer.Argument(help=_("cmd_guide_arg"), autocompletion=_complete_lab_id)] = None,
    print_only: Annotated[bool, typer.Option("--print", help=_("cmd_guide_opt_print"))] = False,
    ouvrir: Annotated[bool, typer.Option("--open", help=_("cmd_guide_opt_open"))] = False,
    lab_home: LabHomeOption = None,
) -> None:
    """Ouvre le guide en ligne du lab dans le navigateur.

    Le cours est publié sur le site du formateur, pas embarqué dans le dépôt :
    on ouvre donc la vraie page plutôt que d'en rapatrier le contenu. Elle
    s'affiche telle qu'elle est publiée, et la lecture compte comme une visite
    réelle du site.
    """
    root = _root(lab_home)
    lang = _lang(root)
    lab = _resolve_lab(root, lab_id, lang)

    try:
        url = guide_url(lab)
    except URLRefusee as refus:
        # Le `doc_url` vient du catalogue. Une valeur refusée n'est pas un
        # `doc_url` absent : le dire, et ne rien afficher de la chaîne
        # fautive — elle peut porter du markup ou des séquences de terminal.
        error(_("url_refusee", field=refus.champ,
                reason=_(refus.cle, **refus.params)))
        info(_("url_refusee_suite"))
        raise typer.Exit(1) from None
    if url is None:
        error(_("guide_no_url", lab_id=texte_affichable(lab.id)))
        raise typer.Exit(1)

    # soft_wrap : une URL coupée sur deux lignes n'est plus copiable ni
    # exploitable dans un pipe. Elle doit sortir d'un seul tenant, même
    # au-delà de la largeur du terminal.
    #
    # `markup=False` : l'URL est validée, donc sans caractère de contrôle,
    # mais elle peut encore contenir des crochets que Rich lirait comme des
    # balises. Une chaîne de catalogue ne pilote pas l'affichage.
    console.print(url, soft_wrap=True, markup=False)
    if print_only or not ouvrir:
        # Le défaut. Une URL syntaxiquement sûre n'est pas une destination
        # approuvée : la valeur vient du catalogue, et c'est l'utilisateur qui
        # décide d'aller là où elle mène. Ouvrir sans le lui demander, c'est
        # laisser un dépôt tiers choisir ce que son navigateur affiche.
        return

    info(_("guide_opening", lab_id=texte_affichable(lab.id)))
    # L'URL reste affichée au-dessus : sur une machine sans navigateur
    # (session SSH, serveur), webbrowser rend False sans rien ouvrir, et
    # l'apprenant doit pouvoir la copier.
    if not webbrowser.open(url):
        error(_("guide_no_browser"))
