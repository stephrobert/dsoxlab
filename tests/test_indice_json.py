"""`hint --json` et `hint --info --json` : demander avant de facturer.

Le plugin annonce le coût dans une fenêtre de confirmation, puis révèle. Le
premier appel ne doit rien écrire dans la base de progression : c'est ce qu'on
vérifie en relisant la base, pas la sortie.
"""

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from dsoxlab.cli import app
from dsoxlab.sessions.store import hints_cost_total, next_hint_index

LAB = """id: demo-indice
title: Demo
level: l1
skills: [x]
distros: [debian13]
doc_url: https://www.stephane-robert.info/docs/x/
{type}runtime:
  type: shell
  workdir: challenge/work
"""
HINTS = (
    "points: 100\nhints:\n"
    "  - {id: un, cost: 5, text_en: 'Look at the logs.', text_fr: 'Regarde les journaux.'}\n"
    "  - {id: deux, cost: 10, text_en: 'Check the port.', text_fr: 'Vérifie le port.'}\n"
)


@pytest.fixture(autouse=True)
def _langue_anglaise(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DSOXLAB_LANG", "en")


def _depot(tmp_path: Path, *, hints: str | None = HINTS, lab_type: str = "") -> Path:
    lab = tmp_path / "labs" / "demo" / "demo-indice"
    (lab / "challenge" / "tests").mkdir(parents=True)
    (tmp_path / "meta.yml").write_text("repo:\n  id: demo\n  category: demo\n", encoding="utf-8")
    (lab / "lab.yaml").write_text(LAB.format(type=lab_type), encoding="utf-8")
    (lab / "README.md").write_text("# Cours\n", encoding="utf-8")
    (lab / "challenge" / "README.md").write_text("# Mission\n", encoding="utf-8")
    (lab / "challenge" / "tests" / "test_functional.py").write_text("", encoding="utf-8")
    if hints is not None:
        (lab / "challenge" / "hints.yaml").write_text(hints, encoding="utf-8")
    return tmp_path


def _hint(racine: Path, *args: str) -> dict:
    res = CliRunner().invoke(app, ["hint", "demo-indice", *args, "--lab-home", str(racine)])
    assert res.exit_code == 0, res.output
    return json.loads(res.output)


def test_info_annonce_le_cout_sans_rien_facturer(tmp_path: Path) -> None:
    racine = _depot(tmp_path)

    doc = _hint(racine, "--info", "--json")

    assert doc == {"schema": 1, "kind": "hint", "lab": "demo-indice", "state": "available",
                   "position": 1, "total": 2, "cost": 5, "spent": 0}
    assert next_hint_index(racine, "demo-indice") == 0
    assert hints_cost_total(racine, "demo-indice") == 0


def test_info_repete_ne_consomme_toujours_rien(tmp_path: Path) -> None:
    racine = _depot(tmp_path)

    for _ in range(3):
        _hint(racine, "--info", "--json")

    assert next_hint_index(racine, "demo-indice") == 0


def test_reveler_facture_et_rend_le_texte(tmp_path: Path) -> None:
    racine = _depot(tmp_path)

    doc = _hint(racine, "--json")

    assert doc["state"] == "revealed"
    assert doc["text"] == "Look at the logs."
    assert (doc["position"], doc["total"], doc["cost"], doc["spent"]) == (1, 2, 5, 5)
    assert hints_cost_total(racine, "demo-indice") == 5


def test_le_second_indice_s_annonce_apres_le_premier(tmp_path: Path) -> None:
    racine = _depot(tmp_path)
    _hint(racine, "--json")

    doc = _hint(racine, "--info", "--json")

    assert (doc["state"], doc["position"], doc["cost"], doc["spent"]) == ("available", 2, 10, 5)


def test_une_fois_tous_reveles_plus_rien_n_est_facture(tmp_path: Path) -> None:
    racine = _depot(tmp_path)
    _hint(racine, "--json")
    _hint(racine, "--json")

    doc = _hint(racine, "--json")

    assert doc["state"] == "all_used" and "text" not in doc
    assert doc["spent"] == 15
    assert hints_cost_total(racine, "demo-indice") == 15


def test_un_lab_sans_indices_le_dit(tmp_path: Path) -> None:
    doc = _hint(_depot(tmp_path, hints=None), "--info", "--json")

    assert doc["state"] == "none"


def test_un_lab_qui_ne_note_personne_ne_facture_rien(tmp_path: Path) -> None:
    racine = _depot(tmp_path, lab_type="lab_type: validation\n")

    doc = _hint(racine, "--json")

    assert doc["state"] == "not_exercise"
    assert hints_cost_total(racine, "demo-indice") == 0


def test_la_langue_choisit_le_texte(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DSOXLAB_LANG", "fr")

    doc = _hint(_depot(tmp_path), "--json")

    assert doc["text"] == "Regarde les journaux."


def test_info_sans_json_est_refuse_et_ne_facture_rien(tmp_path: Path) -> None:
    racine = _depot(tmp_path)

    res = CliRunner().invoke(app, ["hint", "demo-indice", "--info", "--lab-home", str(racine)])

    assert res.exit_code == 2
    assert next_hint_index(racine, "demo-indice") == 0


def test_le_mode_texte_garde_son_comportement(tmp_path: Path) -> None:
    racine = _depot(tmp_path)

    res = CliRunner().invoke(app, ["hint", "demo-indice", "--lab-home", str(racine)])

    assert res.exit_code == 0
    assert next_hint_index(racine, "demo-indice") == 1
