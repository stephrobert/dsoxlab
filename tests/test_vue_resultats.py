"""La vue des résultats que lit une interface : filtrée selon la politique du lab."""

import json
from pathlib import Path

from typer.testing import CliRunner

from dsoxlab.cli import app
from dsoxlab.sessions.store import record_result

LAB = """id: demo-vue
title: Demo
level: l1
skills: [x]
distros: [debian13]
doc_url: https://www.stephane-robert.info/docs/x/
{extra}
runtime:
  type: shell
  workdir: challenge/work
"""

CRITERES = json.dumps([
    {"id": "test_service_actif", "state": "satisfied", "phase": "call", "mention": None},
    {"id": "test_persistance", "state": "unsatisfied", "phase": "call", "mention": None,
     "author_message": "Le service ne démarre pas au boot.\nDeuxième ligne secrète"},
    {"id": "test_pare_feu", "state": "not_evaluated", "phase": "setup", "mention": None},
    {"id": "test_nettoyage", "state": "satisfied", "phase": "teardown", "mention": "teardown_error"},
])


def _depot(tmp_path: Path, extra: str = "") -> Path:
    lab = tmp_path / "labs" / "demo" / "demo-vue"
    (lab / "challenge" / "tests").mkdir(parents=True)
    (tmp_path / "meta.yml").write_text("repo:\n  id: demo\n  category: demo\n", encoding="utf-8")
    (lab / "lab.yaml").write_text(LAB.format(extra=extra), encoding="utf-8")
    (lab / "README.md").write_text("# x\n", encoding="utf-8")
    (lab / "challenge" / "README.md").write_text("# y\n", encoding="utf-8")
    (lab / "challenge" / "tests" / "test_functional.py").write_text("", encoding="utf-8")
    return tmp_path


def _vue(racine: Path) -> dict:
    res = CliRunner().invoke(app, ["scores", "--lab", "demo-vue", "--ui", "--lab-home", str(racine)])
    assert res.exit_code == 0, res.output
    return json.loads(res.output)


def _tentative(racine: Path, score: int, passed: int, criteres: str | None = CRITERES) -> None:
    record_result(racine, lab_id="demo-vue", section="demo", score=score, max_score=100,
                  passed_tests=passed, total_tests=4, hints_used=1, criteria=criteres)


def test_aucune_tentative_n_est_pas_un_score_nul(tmp_path: Path) -> None:
    vue = _vue(_depot(tmp_path))
    assert vue["state"] == "none"
    assert vue["last"] is None and vue["best"] is None and vue["attempts"] == []


def test_la_derniere_tentative_porte_ses_criteres_et_le_meilleur_score(tmp_path: Path) -> None:
    racine = _depot(tmp_path)
    _tentative(racine, 80, 3)
    _tentative(racine, 60, 2)
    vue = _vue(racine)
    assert vue["state"] == "measured" and vue["schema"] == 1
    assert vue["best"] == {"score": 80, "max": 100}
    assert vue["last"]["score"] == 60 and vue["last"]["status"] == "failed"
    assert [a["score"] for a in vue["attempts"]] == [60, 80]
    criteres = {c["id"]: c for c in vue["last"]["criteria"]}
    assert criteres["test_service_actif"]["label"] == "service actif"
    assert criteres["test_persistance"]["state"] == "unsatisfied"
    assert criteres["test_pare_feu"]["state"] == "not_evaluated"
    assert criteres["test_nettoyage"]["mention"] == "teardown_error"


def test_une_observation_est_coupee_a_la_premiere_ligne(tmp_path: Path) -> None:
    racine = _depot(tmp_path)
    _tentative(racine, 50, 2)
    sortie = json.dumps(_vue(racine), ensure_ascii=False)
    assert "Le service ne démarre pas au boot." in sortie
    assert "Deuxième ligne secrète" not in sortie


def test_une_ancienne_ligne_sans_criteres_reste_inconnue(tmp_path: Path) -> None:
    racine = _depot(tmp_path)
    _tentative(racine, 40, 1, criteres=None)
    assert _vue(racine)["last"]["criteria"] is None


def test_une_epreuve_ne_rend_que_le_verdict(tmp_path: Path) -> None:
    racine = _depot(tmp_path, "lab_type: challenge\nexam_passing_score: 70")
    _tentative(racine, 60, 2)
    _tentative(racine, 90, 4)
    brut = CliRunner().invoke(app, ["scores", "--lab", "demo-vue", "--ui", "--lab-home", str(racine)]).output
    vue = json.loads(brut)
    assert vue["state"] == "withheld"
    assert vue["last"] == {"verdict": True}
    assert vue["attempts"] == [] and vue["best"] is None
    # Aucune trace des notes, des critères ou des libellés dans le document.
    for interdit in ("score\"", "test_", "persistance", "criteria", "hints_used", "90", "secrète"):
        assert interdit not in brut.replace("exam_passing_score", ""), interdit


def test_une_epreuve_recalee_dit_non_sans_dire_pourquoi(tmp_path: Path) -> None:
    racine = _depot(tmp_path, "lab_type: capstone\nexam_passing_score: 70")
    _tentative(racine, 60, 2)
    assert _vue(racine)["last"] == {"verdict": False}


def test_lab_inconnu_et_lab_absent_sont_refuses(tmp_path: Path) -> None:
    racine = _depot(tmp_path)
    inconnu = CliRunner().invoke(app, ["scores", "--lab", "nope", "--ui", "--lab-home", str(racine)])
    assert inconnu.exit_code == 1
    sans = CliRunner().invoke(app, ["scores", "--ui", "--lab-home", str(racine)])
    assert sans.exit_code == 1
