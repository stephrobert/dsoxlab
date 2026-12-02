"""`check-release.py` refuse un tag que le test de livraison n'a pas couvert.

Le verdict de `scripts/e2e-livraison.py` doit exister, porter sur le commit à
taguer, avoir été obtenu sur un arbre propre, avec au moins un provider de
machines, sans étape en échec ni commande non jouée.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from typing import Any

import pytest

RACINE = Path(__file__).resolve().parent.parent
TETE = "a" * 40


@pytest.fixture
def cr(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(
        "check_release_livraison", RACINE / "scripts" / "check-release.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "dossier_livraison", lambda: tmp_path)
    monkeypatch.setattr(module, "git", lambda *args: TETE)
    return module


def _verdict(tmp_path: Path, **champs: object) -> None:
    verdict: dict[str, object] = {
        "commit": TETE, "arbre_propre": True, "providers": ["kvm", "incus"],
        "ok": True, "echecs": [], "commandes_non_jouees": [], "etapes": [{}] * 3,
        "date": "2026-12-02T08:00:00+00:00", "journal": "journal",
    }
    verdict.update(champs)
    (tmp_path / "verdict-1.2.3.json").write_text(json.dumps(verdict), encoding="utf-8")


def _rapport(cr: Any) -> Any:
    r = cr.Rapport()
    cr._verifier_livraison(r, "1.2.3")
    return r


def test_sans_verdict_le_tag_est_refuse(cr: Any) -> None:
    assert _rapport(cr).echecs


def test_un_verdict_vert_sur_ce_commit_est_accepte(cr: Any, tmp_path: Path) -> None:
    _verdict(tmp_path)
    assert _rapport(cr).echecs == []


@pytest.mark.parametrize(
    "champs",
    [
        {"commit": "b" * 40},
        {"arbre_propre": False},
        {"providers": []},
        {"ok": False},
        {"echecs": ["provision (kvm)"]},
        {"commandes_non_jouees": ["vm ssh"]},
    ],
    ids=["autre-commit", "arbre-modifie", "sans-machines", "negatif", "etape-ko", "commande-oubliee"],
)
def test_un_verdict_insuffisant_est_refuse(cr: Any, tmp_path: Path, champs: dict[str, object]) -> None:
    _verdict(tmp_path, **champs)
    assert _rapport(cr).echecs


def test_un_verdict_illisible_est_refuse(cr: Any, tmp_path: Path) -> None:
    (tmp_path / "verdict-1.2.3.json").write_text("{", encoding="utf-8")
    assert _rapport(cr).echecs
