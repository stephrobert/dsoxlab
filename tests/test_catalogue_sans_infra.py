"""Un catalogue sans bloc ``infra:`` n'a aucun provider, et non ``kvm`` par défaut.

Le défaut ``kvm`` reste celui d'un bloc ``infra:`` qui omet ``provider``. Sans
bloc du tout, aucun lab ne monte de machine : prêter kvm à ce catalogue faisait
parler d'hyperviseur à une salle de formation sous WSL2, qui n'en aura jamais.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from dsoxlab.discovery.repo import read_repo_metadata
from dsoxlab.models.repo import ProviderUnresolved


def _catalogue(tmp_path: Path, contenu: str) -> Path:
    (tmp_path / "meta.yml").write_text(contenu, encoding="utf-8")
    return tmp_path


def test_sans_bloc_infra_aucun_provider(tmp_path: Path) -> None:
    repo = read_repo_metadata(_catalogue(tmp_path, "repo:\n  id: salle\n"))

    assert repo is not None
    assert repo.infra.provider == ""
    assert repo.infra.providers_available == []
    with pytest.raises(ProviderUnresolved) as exc:
        repo.infra.require_provider()
    assert exc.value.candidates == []


def test_sans_bloc_infra_dsoxlab_provider_ne_suffit_pas(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Sans hôte ni réseau déclarés, un provider forcé n'aurait rien à monter."""
    monkeypatch.setenv("DSOXLAB_PROVIDER", "kvm")
    repo = read_repo_metadata(_catalogue(tmp_path, "repo:\n  id: salle\n"))

    assert repo is not None
    assert repo.infra.provider == ""


def test_bloc_infra_sans_provider_garde_kvm(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Le contrat v1 ne change pas pour un catalogue qui déclare son infra."""
    monkeypatch.delenv("DSOXLAB_PROVIDER", raising=False)
    repo = read_repo_metadata(_catalogue(
        tmp_path,
        "repo:\n  id: avec-infra\ninfra:\n  network: lab-x\n"
        "  hosts:\n    - name: hote.lab\n",
    ))

    assert repo is not None
    assert repo.infra.provider == "kvm"
