"""Le verdict d'un lab, et la phrase qui explique un échec.

Tout ce que le paquet partage pour **noter et diagnostiquer** vit ici : jouer
pytest en streamant les verdicts (``_run_check_with_progress``), enregistrer
la note sous verrou (``_run_check`` / ``_valider``), compter les anomalies de
``validate-structure`` (``_compter``), et composer la phrase actionnable d'un
échec d'infrastructure (``_undefine_command``).

Même convention que ``_commun`` : un ``except`` qui a déjà rendu la cause en
une phrase traduite (``error(...)``) sort par ``raise typer.Exit(n) from
None``, l'affirmation que la cause a été dite à l'utilisateur.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import typer

from ..config import read_context
from ..i18n import _
from ..infra.inventory import InfraNotProvisioned
from ..logging_setup import verbosite
from ..models import LabDefinition, ProviderUnresolved
from ..reporting import (
    console,
    error,
    info,
    print_check_result,
    print_criteres_a_revoir,
    print_echecs_de_tests,
)
from ..security.terminal import texte_affichable
from ..services import (
    CheckResult,
    check_lab,
    echecs_de_tests,
    evaluate_lab,
)
from ..services.politique_affichage import (
    lignes_a_afficher,
    separer_les_non_evalues,
)
from ._commun import _ensure_services, _verrou

#: Les familles de contrôle de ``validate-structure``, dans l'ordre où elles
#: sont jouées. Elles figurent **toutes** dans ``counts``, à zéro s'il le faut :
#: un tableau de bord qui n'aurait pas la clé ne saurait pas si la famille est
#: saine ou si cette version de l'outil ne la connaît pas.
_FAMILLES_ANOMALIES = (
    # `catalog` (0.1.97) : les labs que le moteur ne voit pas — un lab.yaml
    # illisible, ou déclaré au meta.yml et absent du disque. Famille distincte de
    # `contract` parce qu'il ne s'agit pas d'un champ mal rempli mais d'un lab
    # qui manque à tous les autres contrôles (issue #198).
    "contract", "catalog", "unknown_key", "structure", "content", "doc_url",
    "metadata",
    # `stale_doc` (0.9.3) : une phrase de la doc du moteur recopiée dans le
    # catalogue et devenue fausse (#201).
    "stale_doc",
)


def _compter(anomalies: list[dict[str, Any]]) -> dict[str, int]:
    """Le nombre d'anomalies par famille, toutes familles présentes."""
    compte = dict.fromkeys(_FAMILLES_ANOMALIES, 0)
    for anomalie in anomalies:
        compte[str(anomalie["kind"])] += 1
    return compte



def _run_check_with_progress(
    lab: LabDefinition, target: str | None = None, *, quiet: bool = False,
) -> CheckResult:
    """Lance ``check_lab`` en streamant les verdicts pytest dans une
    progress bar Rich.

    ``target`` sélectionne la target du lab sur laquelle valider (labs
    multi-distrib). None = la target ``default`` du lab.

    Affiche un ✔/✘/⊘ par test et une barre M of N. En cas d'échec,
    le caller imprime le résumé/traceback contenu dans ``result.output``.
    """
    from rich.progress import (
        BarColumn,
        MofNCompleteColumn,
        Progress,
        SpinnerColumn,
        TextColumn,
        TimeElapsedColumn,
    )

    state: dict[str, Any] = {"done": 0, "task_id": None}

    # Mode machine : la barre et les verdicts partent sur stdout et
    # rendraient le document JSON illisible. On lance les tests sans rien
    # afficher — mesuré, sans cela la sortie commence par « ℹ Validation… ».
    if quiet:
        return check_lab(lab, target=target)

    with Progress(
        SpinnerColumn(),
        TextColumn("[bold]{task.description}"),
        BarColumn(bar_width=30),
        MofNCompleteColumn(),
        TimeElapsedColumn(),
        transient=False,
        console=console,
    ) as progress:
        task = progress.add_task("Collecte des tests…", total=None)
        state["task_id"] = task

        def on_event(event: dict[str, Any]) -> None:
            etype = event.get("type")
            if etype == "collected":
                total = event.get("total", 0) or None
                progress.update(
                    task,
                    description=_("progress_tests_running", lab_id=texte_affichable(lab.id)),
                    total=total,
                )
            elif etype == "verdict":
                nodeid = event.get("nodeid", "?")
                verdict = event.get("verdict", "?")
                # Raccourcit le nodeid pour l'affichage : ne garde que test_xxx::test_yyy
                short = nodeid.rsplit("/", 1)[-1]
                state["done"] += 1
                progress.update(task, completed=state["done"])
                if verdict == "PASSED":
                    progress.console.print(f"  [green]✔[/green] {short}")
                elif verdict in ("FAILED", "ERROR"):
                    progress.console.print(f"  [red]✘ {short}  [dim]({verdict})[/dim][/red]")
                elif verdict == "SKIPPED":
                    progress.console.print(f"  [dim]⊘ {short}  (skipped)[/dim]")
                else:
                    progress.console.print(f"  [yellow]·[/yellow] {short}  [dim]({verdict})[/dim]")
            # Les autres lignes (log/header/traceback) sont gardées dans
            # result.output et imprimées seulement si le check échoue.

        result = check_lab(lab, target=target, on_event=on_event)
        progress.update(
            task,
            description=_("progress_tests_done", lab_id=texte_affichable(lab.id)),
        )

    return result


def _run_check(
    root: Path, lab: LabDefinition, target: str | None = None, *, quiet: bool = False,
) -> tuple[CheckResult, int, int]:
    """Lance les tests, enregistre le résultat, retourne (result, score, max_score).

    ``target`` (option ``--target``) l'emporte sur la target active de la
    session ; à défaut, la target ``default`` du lab s'applique.
    """
    # Même logique que pour --target : on refuse de NOTER ce qui n'a pas pu
    # tourner. Un lab VM sans infrastructure n'est pas un échec de l'apprenant
    # et ne doit pas lui coûter un 0/100 dans son historique. pytest tourne en
    # sous-processus, donc l'erreur du conftest ne remonterait pas jusqu'ici :
    # il faut vérifier AVANT.
    if lab.runtime.type.value in ("vm", "kvm", "incus"):
        from ..discovery.repo import read_repo_metadata
        from ..infra.inventory import build_inventory, read_terraform_outputs

        repo_meta = read_repo_metadata(root)
        if repo_meta is not None:
            try:
                build_inventory(
                    repo_meta,
                    terraform_outputs=read_terraform_outputs(repo_meta),
                )
            except InfraNotProvisioned:
                error(_("infra_not_provisioned"))
                raise typer.Exit(2) from None
            except ProviderUnresolved as exc:
                # Un dépôt qui déclare plusieurs providers sans qu'aucun ne
                # soit actif : lire les outputs Terraform est impossible, mais
                # ce n'est pas une faute de l'apprenant. Sans ce garde-fou, la
                # traceback remontait telle quelle depuis inventory.py.
                if not exc.candidates:
                    error(_("provider_none_declared"))
                else:
                    error(_("provider_required",
                            candidates=", ".join(exc.candidates),
                            first=exc.candidates[0]))
                raise typer.Exit(2) from None

    # Un --target explicite et inconnu est une ERREUR : on sort avant de
    # lancer quoi que ce soit, sinon une faute de frappe enregistrerait un
    # 0/100 dans l'historique de l'apprenant.
    if target is not None and lab.runtime.target(target) is None:
        declared = ", ".join(t.name for t in lab.runtime.targets) or "-"
        error(_("unknown_target", target=target, declared=declared))
        raise typer.Exit(1)

    # À défaut, la target de session. Elle vaut pour TOUS les labs du dépôt :
    # si celui-ci ne la déclare pas (lab shell, lab mono-target), on l'ignore
    # simplement — ce n'est pas une erreur de l'apprenant.
    if target is None:
        session_target = read_context(root).active_target
        if session_target and lab.runtime.target(session_target) is not None:
            target = session_target

    # Le verrou couvre les services ET pytest. Les tests pilotent la machine
    # du lab (ou ses conteneurs) : deux validations concurrentes se marchent
    # dessus, et la seconde note un état que la première est en train de
    # changer. Il est pris ICI, pas au début : tout ce qui précède ne fait que
    # lire, et refuser une faute de frappe sur `--target` pour cause de verrou
    # serait absurde.
    with _verrou(root, "check"):
        return _valider(root, lab, target, quiet=quiet)


def _valider(
    root: Path, lab: LabDefinition, target: str | None, *, quiet: bool,
) -> tuple[CheckResult, int, int]:
    """Joue les tests et enregistre la note. Appelé sous verrou."""
    # Les services conteneurisés (émulateur cloud, base…) doivent être debout
    # avant que pytest ne s'exécute : les tests pilotent l'API qu'ils exposent.
    _ensure_services(lab, root, quiet=quiet)
    from .protegee import mesure_pour_envoi

    if not quiet:
        info(_("validating", lab_id=texte_affichable(lab.id)))
    result = _run_check_with_progress(lab, target, quiet=quiet)
    if not result.ok and not quiet:
        _montrer_l_echec(lab, result)

    if mesure_pour_envoi(root, lab):
        # ADR-0015 point 9 : le résultat vit sur le serveur. Rien dans la base.
        if not quiet:
            info(_("protege_mesures_pretes", passes=result.passed, total=result.total,
                   lab_id=texte_affichable(lab.id)))
        return result, 0, 0

    evaluation = evaluate_lab(root, lab, result)
    if not lab.is_exercise:
        # AVANT le cas « rien mesuré », qu'il ne faut surtout pas confondre
        # avec celui-ci : ici les tests ont parfaitement tourné, et leur
        # verdict porte sur un guide, pas sur quelqu'un. Dire « rien n'a été
        # mesuré » serait faux et inquiétant.
        if not quiet:
            info(_("check_validation_sans_note"))
        return result, evaluation.score, evaluation.max_score
    if not evaluation.enregistre and not quiet:
        # Rien n'a été mesuré : le dire, plutôt que d'afficher un 0 que
        # l'apprenant lirait comme un exercice raté.
        # Deux causes, deux phrases : un pytest qui n'a RIEN pu collecter
        # n'est pas une suite collectée puis entièrement skippée. Les
        # confondre envoyait chercher un conftest.py qui lève là où le lab
        # n'était simplement pas démarré.
        if result.total == 0:
            error(_("check_rien_mesure"))
            info(_("check_rien_mesure_suite"))
        else:
            error(_("check_tout_skippe", total=result.total))
            info(_("check_tout_skippe_suite", lab_id=texte_affichable(lab.id)))
        return result, evaluation.score, evaluation.max_score
    if quiet:
        # Mode machine : le tableau Rich et le message de confirmation
        # pollueraient le document JSON. Le résultat est tout de même
        # enregistré, comme dans le mode normal.
        return result, evaluation.score, evaluation.max_score
    print_check_result(
        lab.id,
        result.passed,
        result.total,
        evaluation.max_score,
        evaluation.score,
        evaluation.hints_used,
        evaluation.hints_cost,
    )
    info(_("check_result_saved", score=evaluation.score, max_score=evaluation.max_score))
    return result, evaluation.score, evaluation.max_score


def _montrer_l_echec(lab: LabDefinition, result: CheckResult) -> None:
    """Ce que `check` montre quand des tests échouent, selon la politique du lab.

    Sortie de ``_valider`` : la politique d'affichage (`full`, `first-line`,
    `verdict`) a fait passer la fonction au-delà de ce que le cliquet de
    complexité du dépôt accepte.
    """
    # « and not quiet » : sans lui, la sortie pytest précédait le document
    # JSON sur stdout dès qu'un test échouait, et le flux n'était plus
    # analysable. Le cas le plus fréquent en usage réel, et le plus facile
    # à manquer : un lab qui passe n'emprunte jamais cette branche.
    # L'appelant en mode machine retrouve ce texte dans check.output.
    #
    # Par défaut, les NOMS des tests en échec, pas leurs tracebacks. Mesuré
    # sur le lab de démonstration : la sortie brute valait 26 lignes
    # d'`assert False` et de `+ where exists = PosixPath(...)`, affichées à
    # quelqu'un qui apprend l'administration système. Les labs de ce contrat
    # nomment leurs tests en phrases, c'est donc là qu'est l'information.
    #
    # La sortie brute reste accessible, et à deux endroits plutôt qu'un :
    # `-v` pour un humain qui veut creuser, `--json` pour un programme.
    # La retirer serait perdre un diagnostic ; l'imposer, le noyer.
    echecs = echecs_de_tests(result.output)
    politique = lab.feedback_policy
    if politique == "verdict":
        # UNE ÉPREUVE NE DONNE RIEN, pas même avec `-v` : le verdict par
        # critère, jamais la sortie brute de pytest, qui porte les messages
        # que l'auteur a écrits pour guider. Seul un `feedback:` déclaré
        # explicitement par l'auteur ouvre une épreuve.
        _montrer_le_verdict_seul(lab, result)
    elif echecs and not verbosite() and politique != "full":
        # `first-line` : ce que le lab accepte de montrer d'un critère
        # raté. Pas d'invite vers `-v`, qui montrerait tout.
        print_criteres_a_revoir(lignes_a_afficher(lab, result, politique))
    elif echecs and not verbosite():
        # `full` montre tout, mais tout n'est pas de même nature : un critère
        # que la machine n'a PAS PU évaluer n'est pas un travail raté, et il
        # partait jusqu'ici dans la liste des échecs sans un mot (issue #350).
        # Les deux politiques plus serrées faisaient déjà la distinction ; un
        # lab guidé, qui est le premier que l'apprenant rencontre, était le
        # seul à la perdre.
        non_evalues, restants = separer_les_non_evalues(lab, result, echecs)
        print_echecs_de_tests(restants)
        if non_evalues:
            # Après les échecs, et sous le même titre : ce sont deux natures de
            # ligne dans une seule liste, pas deux listes.
            print_criteres_a_revoir(non_evalues, entete=False)
        info(_("check_sortie_complete", lab_id=texte_affichable(lab.id)))
    else:
        console.print(result.output)


def _montrer_le_verdict_seul(lab: LabDefinition, result: CheckResult) -> None:
    """Une épreuve échouée : le libellé et le verdict de chaque critère, rien d'autre.

    Avec `-v`, l'apprenant demande le détail : on lui dit qu'il n'existe pas
    pour une épreuve, plutôt que de le lui donner ou de se taire.
    """
    lignes = lignes_a_afficher(lab, result, "verdict")
    if lignes:
        print_criteres_a_revoir(lignes)
    if verbosite():
        info(_("check_detail_epreuve_indisponible"))


def _undefine_command(orphans: dict[str, str]) -> str:
    """La commande exacte qui retire des machines restées sur l'hyperviseur.

    Rendue copiable telle quelle : dire « supprime-les » sans donner le geste
    laisse l'apprenant chercher ``virsh undefine``, qu'aucune page du parcours
    ne lui a montré. ``sudo`` sans ``-n``, ici : c'est un humain qui la tape,
    un mot de passe demandé au terminal ne pose aucun problème.
    """
    return "; ".join(
        f"sudo virsh undefine --nvram {domain}" for domain in sorted(orphans.values())
    )
