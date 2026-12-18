"""Un lab actif dont l'environnement a disparu se relance depuis l'espace (#459).

Cas rapporté le 2026-12-18 : `db1.lab` détruit depuis Resources, le lab reste
actif dans le contexte, mais sa préparation n'est plus reprenable. L'espace
refusait alors tout : `s` disait « déjà actif : reprenez-le (r) », `r` disait
« pas l'environnement actif », `x` aussi. Seul `dsoxlab start` en CLI en
sortait. `s` doit faire ce que fait la CLI : préparer le lab de nouveau.

Un lab actif ET reprenable se reprend toujours, il ne se relance pas.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from dsoxlab.models.runtime import RuntimeConfig, RuntimeType
from dsoxlab.services import workspace


def _entry() -> dict[str, object]:
    return {"id": "demo", "title": "demo", "installed": True, "managed": True,
            "active": True, "description": "", "repository": ""}


def _lab() -> SimpleNamespace:
    return SimpleNamespace(id="lab", title="Example", section="linux", level="l1",
                           lab_type="lab", bloc=1, bloc_order=1, skills=["shell"],
                           difficulty="beginner", estimated_time="30m", is_offered=True,
                           feedback_policy="full", exam_passing_score=0, doc_url="https://exemple.fr/guide/",
                           runtime=RuntimeConfig(type=RuntimeType.SHELL))


@pytest.fixture
def catalogue(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(workspace, "_catalogs", lambda: ([_entry()], {"demo": tmp_path}))
    monkeypatch.setattr(workspace, "discover_labs", lambda *args, **kwargs: [_lab()])
    return tmp_path


def test_un_lab_actif_sans_preparation_reprenable_se_relance(
    catalogue: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(workspace, "_active", lambda root: ("lab", None))
    assert workspace.command_for("start", "demo", "lab") == [
        "start", "lab", "--immersive", "--lab-home", str(catalogue),
    ]


def test_un_lab_actif_et_reprenable_se_reprend_et_ne_se_relance_pas(
    catalogue: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(workspace, "_active", lambda root: ("lab", "lab"))
    with pytest.raises(ValueError, match=r"resume|reprenez"):
        workspace.command_for("start", "demo", "lab")
