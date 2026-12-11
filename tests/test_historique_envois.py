from __future__ import annotations

import json
from pathlib import Path

import pytest

from dsoxlab.services import historique_envois as h


@pytest.fixture(autouse=True)
def _etat(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path))


def test_un_envoi_est_garde_le_plus_recent_en_premier() -> None:
    h.enregistrer("cat", outcome="written", portal="p.example", added=3, total=12, revision=2)
    h.enregistrer("cat", outcome="failed", portal="p.example", error="503")
    lignes = h.lire("cat")
    assert [x["outcome"] for x in lignes] == ["failed", "written"]
    assert lignes[1]["added"] == 3 and lignes[0]["error"] == "503"
    assert oct(h.chemin("cat").stat().st_mode & 0o777) == "0o600"


def test_le_fichier_est_plafonne_et_une_ligne_abimee_est_ignoree() -> None:
    for _ in range(h.PLAFOND + 5):
        h.enregistrer("cat", outcome="current")
    with h.chemin("cat").open("a", encoding="utf-8") as f:
        f.write("pas du json\n" + json.dumps({"outcome": "autre", "at": "x"}) + "\n")
    assert len(h.chemin("cat").read_text().splitlines()) == h.PLAFOND + 2
    assert len(h.lire("cat", 1000)) == h.PLAFOND


def test_sans_fichier_la_liste_est_vide_et_rien_de_secret_n_est_ecrit() -> None:
    assert h.lire("absent") == []
    h.enregistrer("cat", outcome="written", added=1)
    assert set(json.loads(h.chemin("cat").read_text())) == {
        "at", "outcome", "added", "duplicates", "excluded", "total", "revision", "portal", "error"}


def test_push_history_lit_le_fichier_sans_portail(tmp_path: Path) -> None:
    from typer.testing import CliRunner

    from dsoxlab.cli import app

    (tmp_path / "labs").mkdir()
    (tmp_path / "meta.yml").write_text("repo:\n  id: demo\n", encoding="utf-8")
    h.enregistrer("demo", outcome="written", portal="p.example", added=2, total=5, revision=1)
    result = CliRunner().invoke(app, ["push", "--history", "--json", "--lab-home", str(tmp_path)])
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["syncs"][0]["added"] == 2
