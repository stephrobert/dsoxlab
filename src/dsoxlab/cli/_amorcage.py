"""L'amorçage de la CLI : ce qui se joue avant et après toute commande.

Trois moments encadrent chaque invocation, et rien d'autre ne vit ici :

- ``_version_callback`` répond à ``--version`` avant tout le reste ;
- ``_bootstrap``, le callback global de l'app, initialise le journal et la
  langue UI avant que la sous-commande ne s'exécute ;
- ``_notify_update_available``, posé par ``atexit``, parle en tout dernier,
  sur stderr, et jamais au détriment de la commande qui vient de tourner.
"""

from __future__ import annotations

import atexit
import os
import sys
from typing import Annotated

import typer

from .. import __version__
from ..config import get_lab_home
from ..i18n import _, get_lang, set_lang
from ..logging_setup import configurer as configurer_journal
from ..reporting import console, update_console
from ._commun import _lang
from ._socle import app


def _version_callback(value: bool) -> None:
    """Affiche la version puis quitte (option ``--version`` eager)."""
    if value:
        console.print(f"dsoxlab {__version__}")
        raise typer.Exit()


@app.callback(invoke_without_command=True)
def _bootstrap(
    ctx: typer.Context,
    version: Annotated[
        bool,
        typer.Option(
            "--version",
            help=_("opt_version_help"),
            callback=_version_callback,
            is_eager=True,
        ),
    ] = False,
    verbose: Annotated[
        int,
        typer.Option("--verbose", "-v", count=True, help=_("opt_verbose")),
    ] = 0,
    debug: Annotated[
        bool,
        typer.Option("--debug", help=_("opt_debug")),
    ] = False,
) -> None:
    """Initialise la langue UI et la journalisation avant toute commande."""
    # Avant le retour anticipé : `dsoxlab -v` sans sous-commande doit tout de
    # même écrire son journal, et c'est aussi ce qui garantit qu'une commande
    # qui échoue très tôt laisse une trace.
    configurer_journal(verbose, debug=debug)

    if ctx.invoked_subcommand is None:
        # La langue AVANT l'accueil : il est entièrement traduit, et le choisir
        # après l'aurait affiché en anglais sur une machine française.
        _choisir_la_langue()
        _accueil()
        return
    _choisir_la_langue()

    # Pour TOUS les enfants, pas seulement ansible-runner : `check` lance
    # testinfra, qui passe aussi par ssh et ses sockets de multiplexage.
    from ..infra.ansible import _dossier_de_controle_court

    dossier_court = _dossier_de_controle_court()
    if dossier_court is not None:
        os.environ["ANSIBLE_SSH_CONTROL_PATH_DIR"] = dossier_court

    # L'avis de mise à jour est posé ici, mais affiché à la toute fin par
    # atexit : c'est le seul moyen qu'il soit le dernier message, y compris
    # quand la commande sort en erreur ou lève typer.Exit.
    atexit.register(_notify_update_available)


def _choisir_la_langue() -> None:
    """Aligne la langue d'affichage sur le contexte du dépôt courant.

    Aveugle et silencieux, volontairement : choisir la langue est un préalable
    à TOUTES les commandes. Sans contexte de lab, on continue en langue par
    défaut ; échouer ici empêcherait jusqu'à `dsoxlab --help`.
    """
    try:
        root = get_lab_home()
        set_lang(_lang(root))
    except Exception:  # noqa: S110, BLE001
        pass  # silencieux si LAB_HOME introuvable


def _accueil() -> None:
    """Ce que `dsoxlab` seul affiche : l'état, puis le geste suivant.

    Le geste dépend de l'état, et c'est tout l'intérêt : proposer
    « dsoxlab start » à qui n'a aucun catalogue ne l'avance pas, et proposer
    « catalog add » à qui en a déjà trois le renvoie en arrière.
    """
    from ..reporting.console import afficher_accueil
    from ..services import catalog

    # Chaque lecture est protégée : un accueil ne doit jamais être ce qui
    # casse. Un dossier de catalogues illisible rend une liste vide, et
    # l'accueil guide alors vers l'installation — ce qui reste un bon conseil.
    try:
        poses = catalog.installes()
    except Exception:  # noqa: BLE001
        poses = []
    try:
        actif = catalog.nom_actif()
    except Exception:  # noqa: BLE001
        actif = None
    try:
        connus = [
            (c.id, c.description(get_lang()), c.depot)
            for c in catalog.proposes(catalog.lire_manifeste())
        ]
    except Exception:  # noqa: BLE001
        connus = []

    afficher_accueil(
        version=__version__,
        installes=[c.id for c in poses],
        # L'URL plutôt que l'identifiant : `catalog add <url>` nomme le
        # catalogue d'après l'URL, `catalog add <nom>` d'après le manifeste.
        # Comparer les identifiants faisait donc réapparaître en
        # « installable » un catalogue déjà posé.
        depots_installes=[c.depot for c in poses if c.depot],
        actif=actif,
        connus=connus,
        machines_a_monter=_machines_a_monter(),
    )


def _machines_a_monter() -> bool:
    """Le catalogue actif demande-t-il de monter des machines ?

    Lit le seul `meta.yml` du catalogue actif, et pas ses labs : un scan
    complet coûte 95 ms sur un catalogue de 113 labs, pour une question à
    laquelle un fichier répond. Le critère est celui que `doctor` applique
    depuis la 0.1.88, `infra.hosts` non vide, et il doit rester le même : deux
    écrans qui décident différemment de ce qu'est un catalogue « à machines »
    finiraient par se contredire.

    Rend ``False`` à la moindre difficulté. Un accueil ne doit jamais être ce
    qui casse, et se taire sur un bloc d'infrastructure est sans conséquence.
    """
    try:
        from ..config import get_lab_home
        from ..discovery.repo import read_repo_metadata

        meta = read_repo_metadata(get_lab_home())
    except Exception:  # noqa: BLE001
        return False
    return bool(meta is not None and meta.infra.hosts)


def _notify_update_available() -> None:
    """Affiche l'avis de mise à jour, en dernier, sur stderr.

    Sur stderr et pas stdout : une commande en `--json` doit rendre un
    document lisible par un programme, quoi qu'il arrive. Et seulement si
    stderr est un terminal, pour ne pas polluer les journaux d'une CI ni la
    sortie capturée par un script.
    """
    if not sys.stderr.isatty():
        return
    try:
        from ..services.update_check import available_update

        latest = available_update(__version__)
        if latest is None:
            return
        update_console.print(
            _("update_available", latest=latest, current=__version__)
        )
    # Aveugle, et c'est le but : un avis de mise à jour ne casse jamais la
    # commande que l'utilisateur a lancée, quelle que soit la panne réseau,
    # de parsing ou d'affichage rencontrée.
    except Exception:  # noqa: BLE001
        return
