"""`scripts/garde-tag.py` refuse un tag de version sans test de livraison vert.

Le garde vit dans `pre-push.legacy`, parce que pre-commit ne lance aucun hook
quand le commit poussé est déjà sur le remote, le cas d'un tag sur `main`.
Ces tests jouent le garde avec l'entrée exacte que git lui donne.
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

RACINE = Path(__file__).resolve().parent.parent
ZERO = "0" * 40


def _charger(nom: str, fichier: str) -> Any:
    spec = importlib.util.spec_from_file_location(nom, RACINE / "scripts" / fichier)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def garde(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Any:
    module = _charger("garde_tag", "garde-tag.py")
    cr = _charger("check_release_garde", "check-release.py")
    monkeypatch.setattr(cr, "dossier_livraison", lambda: tmp_path)
    monkeypatch.setattr(module, "_check_release", lambda: cr)
    monkeypatch.setattr(module, "commit_du_tag", lambda sha: "c" * 40)
    return module


def _verdict(dossier: Path, version: str, **champs: object) -> None:
    verdict: dict[str, object] = {
        "commit": "c" * 40, "arbre_propre": True, "providers": ["kvm"], "ok": True,
        "echecs": [], "commandes_non_jouees": [], "etapes": [], "journal": "j",
    }
    verdict.update(champs)
    (dossier / f"verdict-{version}.json").write_text(json.dumps(verdict), encoding="utf-8")


def _ligne(ref: str, sha: str = "d" * 40) -> str:
    return f"{ref} {sha} {ref} {ZERO}\n"


def test_un_push_de_branche_passe_sans_verdict(garde: Any) -> None:
    assert garde.verifier(_ligne("refs/heads/main")) == 0


def test_un_tag_de_version_sans_verdict_est_refuse(garde: Any) -> None:
    assert garde.verifier(_ligne("refs/tags/v1.2.3")) == 1


def test_un_tag_de_version_avec_verdict_vert_passe(garde: Any, tmp_path: Path) -> None:
    _verdict(tmp_path, "1.2.3")
    assert garde.verifier(_ligne("refs/tags/v1.2.3")) == 0


def test_un_verdict_d_un_autre_commit_est_refuse(garde: Any, tmp_path: Path) -> None:
    _verdict(tmp_path, "1.2.3", commit="e" * 40)
    assert garde.verifier(_ligne("refs/tags/v1.2.3")) == 1


def test_supprimer_un_tag_n_exige_rien(garde: Any) -> None:
    assert garde.verifier(f"(delete) {ZERO} refs/tags/v1.2.3 {'d' * 40}\n") == 0


def test_un_tag_qui_n_est_pas_une_version_passe(garde: Any) -> None:
    assert garde.verifier(_ligne("refs/tags/essai")) == 0


def test_le_garde_installe_est_appele_par_le_hook_de_pre_commit(tmp_path: Path) -> None:
    """`--installer` pose pre-push.legacy, exécutable, dans le dossier commun."""
    depot = tmp_path / "depot"
    subprocess.run(["git", "init", "-q", str(depot)], check=True)
    module = _charger("garde_tag_installer", "garde-tag.py")
    module.RACINE = depot
    assert module.installer() == 0
    hook = depot / ".git" / "hooks" / "pre-push.legacy"
    assert hook.is_file() and hook.stat().st_mode & 0o111
    assert "garde-tag.py" in hook.read_text(encoding="utf-8")
