"""`course --json` et `challenge --json` : le document que lit l'afficheur du plugin."""

import json
from pathlib import Path

from typer.testing import CliRunner

from dsoxlab.cli import app

LAB_YAML = """id: demo-json
title: Demo
level: l1
skills: [x]
distros: [debian13]
doc_url: https://www.stephane-robert.info/docs/x/
runtime:
  type: shell
  workdir: challenge/work
"""


def _depot(tmp_path: Path, *, sections: bool = False, doc_url: str | None = None) -> Path:
    lab = tmp_path / "labs" / "demo" / "demo-json"
    (lab / "challenge" / "tests").mkdir(parents=True)
    (tmp_path / "meta.yml").write_text("repo:\n  id: demo\n  category: demo\n", encoding="utf-8")
    yaml = LAB_YAML if doc_url is None else LAB_YAML.replace(
        "https://www.stephane-robert.info/docs/x/", doc_url)
    (lab / "lab.yaml").write_text(yaml, encoding="utf-8")
    (lab / "README.md").write_text("# Cours\n\nUn **gras** et `code`.\n", encoding="utf-8")
    (lab / "challenge" / "README.md").write_text("# Mission\n\n- un\n- deux\n", encoding="utf-8")
    (lab / "challenge" / "tests" / "test_functional.py").write_text("", encoding="utf-8")
    if sections:
        (lab / "course").mkdir()
        for i, titre in enumerate(("Racines", "Fichiers", "Droits"), start=1):
            (lab / "course" / f"0{i}.md").write_text(f"# {titre}\n\nContenu {i}\n", encoding="utf-8")
        (lab / "course.yaml").write_text(
            "sections:\n" + "".join(
                f"  - id: s{i}\n    title: {t}\n    file: course/0{i}.md\n"
                for i, t in enumerate(("Racines", "Fichiers", "Droits"), start=1)),
            encoding="utf-8")
    return tmp_path


def _json(racine: Path, *args: str) -> dict:
    res = CliRunner().invoke(app, ["course", "demo-json", "--json", *args, "--lab-home", str(racine)])
    assert res.exit_code == 0, res.output
    return json.loads(res.output)


def test_le_cours_sans_sections_est_un_seul_document(tmp_path: Path) -> None:
    doc = _json(_depot(tmp_path))
    assert doc["schema"] == 1 and doc["kind"] == "course" and doc["lab"] == "demo-json"
    assert doc["markdown"].startswith("# Cours")
    assert "Un **gras** et `code`." in doc["markdown"]
    assert doc["sections"] == [] and doc["section"] is None
    assert doc["doc_url"].startswith("https://www.stephane-robert.info/docs/x/?utm_source=dsoxlab")


def test_une_adresse_refusee_par_le_moteur_devient_null(tmp_path: Path) -> None:
    doc = _json(_depot(tmp_path, doc_url="javascript:alert(1)"))
    assert doc["doc_url"] is None


def test_le_cours_en_sections_sert_la_premiere_puis_suit_la_position(tmp_path: Path) -> None:
    racine = _depot(tmp_path, sections=True)
    premiere = _json(racine)
    assert premiere["section"] == {"id": "s1", "title": "Racines", "position": 1, "total": 3}
    assert [s["id"] for s in premiere["sections"]] == ["s1", "s2", "s3"]
    assert "Contenu 1" in premiere["markdown"]
    assert _json(racine, "--next")["section"]["position"] == 2
    assert _json(racine, "--next")["section"]["position"] == 3
    # Au-delà de la fin on reste sur la dernière.
    assert _json(racine, "--next")["section"]["position"] == 3
    assert _json(racine, "--prev")["section"]["position"] == 2
    assert _json(racine, "--section", "s1")["section"]["position"] == 1


def test_all_donne_le_cours_entier_meme_decoupe(tmp_path: Path) -> None:
    doc = _json(_depot(tmp_path, sections=True), "--all")
    assert doc["section"] is None
    assert len(doc["sections"]) == 3
    assert doc["markdown"].startswith("# Cours")


def test_le_challenge_en_json(tmp_path: Path) -> None:
    racine = _depot(tmp_path)
    res = CliRunner().invoke(app, ["challenge", "demo-json", "--json", "--lab-home", str(racine)])
    assert res.exit_code == 0, res.output
    doc = json.loads(res.output)
    assert doc["kind"] == "challenge" and doc["schema"] == 1
    assert doc["markdown"].startswith("# Mission") and "- un\n- deux" in doc["markdown"]


def test_un_cours_decoupe_seulement_par_ses_titres_reste_entier(tmp_path: Path) -> None:
    racine = _depot(tmp_path)
    lab = racine / "labs" / "demo" / "demo-json"
    (lab / "README.md").write_text("# Cours\n\nIntro.\n\n## Un\n\nA\n\n## Deux\n\nB\n", encoding="utf-8")
    doc = _json(racine)
    assert doc["section"] is None and doc["sections"] == []
    assert "## Deux" in doc["markdown"] and "B" in doc["markdown"]
