"""`check` d'un lab protégé qui écrit des mesures : il mesure, et n'inscrit rien."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from dsoxlab.cli import app

META = """schema_version: 1
repo:
  id: defis
  category: defis
learning:
  sync:
    protocol: learner-sync/1
    api: https://portail.example.org
    issuer: https://portail.example.org
    oauth_domain: https://portail.example.org
    client_id: cli
    callback_port: 8776
  protected:
    protocol: dsoxlab-challenge/1
"""

LAB = """id: defi-1
title: Defi
level: l1
skills: [x]
distros: [debian13]
doc_url: https://example.org/
lab_type: challenge
runtime:
  type: shell
  workdir: challenge/work
"""

COLLECTE = """collect:
  - id: mesures
    kind: content
    path: mesures.json
"""

TEST = """from pathlib import Path


def test_mesure():
    travail = Path(__file__).resolve().parents[1] / "work"
    travail.mkdir(exist_ok=True)
    (travail / "mesures.json").write_text('{"web_uid": 10001}')
"""


def _catalogue(racine: Path, contrat: str) -> Path:
    lab = racine / "labs" / "defi-1"
    (lab / "challenge" / "tests").mkdir(parents=True)
    (racine / "meta.yml").write_text(META)
    (lab / "lab.yaml").write_text(contrat)
    (lab / "challenge" / "tests" / "test_functional.py").write_text(TEST)
    return lab


def test_check_mesure_et_n_inscrit_rien(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "etat"))
    lab = _catalogue(tmp_path / "c", LAB + COLLECTE)

    sortie = CliRunner().invoke(app, ["check", "defi-1", "--lab-home", str(tmp_path / "c")])

    assert sortie.exit_code == 0, sortie.output
    assert (lab / "challenge" / "work" / "mesures.json").is_file()
    assert "dsoxlab evaluate defi-1" in " ".join(sortie.output.split())
    scores = CliRunner().invoke(app, ["scores", "--json", "--lab-home", str(tmp_path / "c")])
    assert "defi-1" not in scores.output


def test_sans_collecteur_de_contenu_check_reste_refuse(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "etat"))
    _catalogue(tmp_path / "c", LAB)

    sortie = CliRunner().invoke(app, ["check", "defi-1", "--lab-home", str(tmp_path / "c")])

    assert sortie.exit_code == 2
