"""Démontage déclaré par le catalogue : ``meta.yml: teardown``.

Un catalogue sans ``infra:`` (terraform-training, ardoise…) n'a rien que
``terraform destroy`` puisse retirer, et pourtant ses labs laissent des choses
debout sur le poste : conteneurs, clusters, volumes. dsoxlab ne sait pas
lesquelles, et ne doit pas le savoir : c'est le catalogue qui les a créées, c'est
donc lui qui sait les retirer.

``teardown`` désigne un playbook du catalogue, joué sur ``localhost`` comme le
``setup.yaml`` d'un lab ``shell``. Le moteur n'en lit pas le contenu.
"""

from __future__ import annotations

import logging
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

from ..infra import ansible as ansible_infra
from ..models.repo import RepoMetadata
from ..runtimes.shell import cause_d_echec

logger = logging.getLogger(__name__)

EventCallback = Callable[[dict[str, Any]], None]


class TeardownError(Exception):
    """Le démontage ne peut pas se jouer, ou a échoué.

    ``cle`` est une clé i18n : le message s'affiche à l'apprenant, la CLI le
    compose dans sa langue.
    """

    def __init__(self, cle: str, **params: object) -> None:
        super().__init__(cle)
        self.cle = cle
        self.params = params


def playbook_du_catalogue(repo_meta: RepoMetadata) -> Path:
    """Résout ``teardown`` en un fichier qui reste dans le catalogue.

    Même règle que ``infra.bootstrap`` : ni chemin absolu, ni ``..``, et le
    fichier doit exister. Un démontage déclaré et absent ne doit pas passer pour
    un démontage réussi.
    """
    declare = repo_meta.teardown.strip()
    candidat = Path(declare)
    if not declare or candidat.is_absolute() or ".." in candidat.parts:
        raise TeardownError("teardown_hors_depot", path=declare)
    chemin = repo_meta.path / candidat
    if not chemin.is_file():
        raise TeardownError("teardown_absent", path=declare)
    return chemin


def jouer(repo_meta: RepoMetadata, on_event: EventCallback | None = None) -> None:
    """Joue le playbook de démontage. Un échec lève ``TeardownError``."""
    playbook = playbook_du_catalogue(repo_meta)
    logger.info("teardown: playing %s", playbook)
    resultat = ansible_infra.run_playbook(
        playbook_path=playbook,
        inventory={"all": {"hosts": {"localhost": {
            "ansible_connection": "local",
            "ansible_python_interpreter": sys.executable,
        }}}},
        extra_vars={"repo_id": repo_meta.id, "repo_root": str(repo_meta.path)},
        on_event=on_event,
    )
    if not resultat.ok:
        raise TeardownError(
            "teardown_echoue",
            playbook=repo_meta.teardown,
            rc=resultat.rc,
            status=resultat.status,
            cause=cause_d_echec(resultat.stdout),
        )
