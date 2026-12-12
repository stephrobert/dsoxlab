"""Après `reset`, le lab reste « à reprendre » : l'espace de formation peut le reprendre et le nettoyer (#469).

Mesuré en 0.13.4 dans une VM Ubuntu 24.04 neuve, sur le lab de démonstration : avant `reset`,
l'espace lisait ``active_lab = premiers-pas`` et ``resume_lab = premiers-pas`` ; après « ✔ Lab
réinitialisé. », ``resume_lab`` valait ``None``. `reset` invalidait la préparation sans en poser une
nouvelle. Dans l'espace, `s` refusait (« déjà actif »), `r` et `x` refusaient (« pas l'environnement
actif ») : il ne restait que `dsoxlab clean` en ligne de commande. La fiche N26 du tutoriel vidéo n'a
pas pu se tourner.
"""
from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from dsoxlab.cli import app
from dsoxlab.config import set_active_lab
from dsoxlab.discovery.scanner import discover_labs
from dsoxlab.services import reprise, workspace

runner = CliRunner()


def _preparer(catalogue: Path) -> None:
    """L'état que laisse un `run` réussi : le lab actif, et sa préparation notée."""
    lab = next(lab for lab in discover_labs(catalogue) if lab.id == "premier")
    (lab.path / lab.runtime.workdir).mkdir(parents=True, exist_ok=True)
    set_active_lab(catalogue, lab.id)
    reprise.enregistrer(catalogue, lab, None)


def test_avant_reset_le_lab_est_actif_et_a_reprendre(catalogue: Path) -> None:
    _preparer(catalogue)
    assert workspace._active(catalogue) == ("premier", "premier")


def test_apres_reset_le_lab_reste_a_reprendre(catalogue: Path) -> None:
    _preparer(catalogue)
    resultat = runner.invoke(app, ["reset", "premier", "--yes"])
    assert resultat.exit_code == 0, resultat.output
    assert workspace._active(catalogue) == ("premier", "premier"), (
        "après reset, l'espace doit pouvoir reprendre (r) et nettoyer (x) le lab"
    )


def test_apres_reset_l_espace_propose_le_nettoyage(catalogue: Path) -> None:
    """`x` exige un lab à la fois actif et à reprendre : c'est ce que `_clean_command` vérifie."""
    _preparer(catalogue)
    assert runner.invoke(app, ["reset", "premier", "--yes"]).exit_code == 0
    active, resumable = workspace._active(catalogue)
    lab = next(lab for lab in discover_labs(catalogue) if lab.id == "premier")
    assert workspace._clean_command(catalogue, lab, active, resumable)[:2] == ["clean", "premier"]


def test_un_reset_en_echec_ne_pose_aucune_preparation(
    catalogue: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Un reset qui échoue ne doit pas faire croire que le lab est prêt à reprendre."""
    from dsoxlab.cli import progression

    _preparer(catalogue)

    def echoue(*_a: object, **_k: object) -> None:
        raise RuntimeError("setup en échec")

    monkeypatch.setattr(progression, "reset_lab", echoue)
    resultat = runner.invoke(app, ["reset", "premier", "--yes"])
    assert resultat.exit_code == 2, resultat.output
    assert workspace._active(catalogue)[1] is None
