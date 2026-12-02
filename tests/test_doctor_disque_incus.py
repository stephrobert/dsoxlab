"""Le disque du pool Incus se mesure, comme celui du pool libvirt.

Avant la 0.11.5, `_check_resources` déclarait le stockage Incus « non
mesurable » : le contrôle sortait en `unknown` sur toute machine incus, donc
`doctor --strict` en 10, sans aucun geste possible pour passer au vert. Trouvé
par le test de livraison le 2026-12-02.
"""

from __future__ import annotations

import subprocess

import pytest

from dsoxlab.models.repo import HostDefinition, InfraDefinition
from dsoxlab.services import doctor

#: Sortie réelle de `incus storage info default --bytes`, incus 7.2, pool zfs.
SORTIE_INCUS = """info:
  description: ""
  driver: zfs
  name: default
  space used: "13597530112"
  total space: "30685528064"
used by:
  images:
    - 0f997d65b41f90caa274a644d6ce3abbd6e4ddf508d4e8b83ebb97b4391ff9f1
"""


def _infra() -> InfraDefinition:
    return InfraDefinition(
        provider="incus",
        hosts=[HostDefinition(name="a.lab", ram_mb=1024, disk_gb=10)],
    )


def _sonde(sortie: str, code: int = 0) -> object:
    def sonder(argv: list[str], **_kw: object) -> subprocess.CompletedProcess[str]:
        assert argv[:3] == ["incus", "storage", "info"]
        return subprocess.CompletedProcess(argv, code, sortie, "")
    return sonder


def test_l_espace_libre_se_lit_dans_la_sortie_reelle(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(doctor, "_sonder", _sonde(SORTIE_INCUS))
    # (30685528064 - 13597530112) / 2**30 = 15,9 → 15 Gio
    assert doctor._incus_pool_available_gb("default") == 15


def test_un_pool_muet_n_est_pas_mesure(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(doctor, "_sonder", _sonde("", code=1))
    assert doctor._incus_pool_available_gb("default") is None


def test_une_sortie_sans_les_deux_tailles_n_est_pas_mesuree(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(doctor, "_sonder", _sonde('info:\n  space used: "12"\n'))
    assert doctor._incus_pool_available_gb("default") is None


def test_incus_mesure_passe_au_vert(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(doctor, "_mem_available_mb", lambda: 8192)
    monkeypatch.setattr(doctor, "_incus_pool_available_gb", lambda pool: 15)

    check = doctor._check_resources(_infra(), "incus")

    assert check.state == doctor.STATE_OK
    assert "default" in check.detail


def test_incus_muet_reste_inconnu(monkeypatch: pytest.MonkeyPatch) -> None:
    """Une sonde qui n'aboutit pas ne vaut toujours jamais « ok »."""
    monkeypatch.setattr(doctor, "_mem_available_mb", lambda: 8192)
    monkeypatch.setattr(doctor, "_incus_pool_available_gb", lambda pool: None)

    assert doctor._check_resources(_infra(), "incus").state == doctor.STATE_UNKNOWN
