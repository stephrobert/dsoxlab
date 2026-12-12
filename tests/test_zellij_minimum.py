"""Zellij 0.45.1 minimum : `doctor` le contrôle, `tui` et `--immersive` refusent en dessous.

Décidé par Stéphane le 2026-12-12. Le plugin de l'espace est éprouvé avec la 0.45.1, et
`zellij action switch-session` (#475) n'existe pas en 0.43.1. Avant, toute version passait
au vert, et une version trop ancienne cassait l'espace sans rien dire.
"""
from __future__ import annotations

import subprocess
from types import SimpleNamespace
from typing import Any

import pytest

from dsoxlab.i18n import _
from dsoxlab.services import immersive
from dsoxlab.services.doctor_controles import outillage
from dsoxlab.services.doctor_controles.modele import STATE_UNKNOWN
from dsoxlab.services.doctor_controles.remedes import ZELLIJ_MINIMUM


def test_le_minimum_est_0_45_1() -> None:
    assert ZELLIJ_MINIMUM == (0, 45, 1)


def _doctor_voit(monkeypatch: pytest.MonkeyPatch, sortie: str) -> Any:
    monkeypatch.setattr(outillage.shutil, "which", lambda nom: f"/usr/bin/{nom}")
    monkeypatch.setattr(
        outillage._doctor(), "_sonder",
        lambda commande, **_: SimpleNamespace(returncode=0, stdout=sortie, stderr=""),
    )
    return outillage._check_zellij()


@pytest.mark.parametrize("sortie", ["zellij 0.43.1\n", "zellij 0.44.3\n", "zellij 0.45.0\n"])
def test_doctor_refuse_une_version_trop_ancienne(monkeypatch: pytest.MonkeyPatch, sortie: str) -> None:
    controle = _doctor_voit(monkeypatch, sortie)
    assert not controle.ok
    assert "0.45.1" in controle.detail
    assert controle.remede is not None and controle.remede.cle == "zellij"


@pytest.mark.parametrize("sortie", ["zellij 0.45.1\n", "zellij 0.46.1\n", "zellij 1.0.0\n"])
def test_doctor_accepte_0_45_1_et_au_dela(monkeypatch: pytest.MonkeyPatch, sortie: str) -> None:
    assert _doctor_voit(monkeypatch, sortie).ok


def test_doctor_ne_conclut_pas_sur_une_version_illisible(monkeypatch: pytest.MonkeyPatch) -> None:
    controle = _doctor_voit(monkeypatch, "zellij-factice\n")
    assert controle.state == STATE_UNKNOWN


def _zellij_en_version(monkeypatch: pytest.MonkeyPatch, version: str) -> None:
    monkeypatch.delenv("ZELLIJ", raising=False)
    monkeypatch.setattr(immersive.shutil, "which", lambda _nom: "/usr/bin/zellij")
    monkeypatch.setattr(immersive.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(immersive.sys.stdout, "isatty", lambda: True)
    monkeypatch.setattr(
        immersive.subprocess, "run",
        lambda argv, **_kw: subprocess.CompletedProcess(argv, 0, stdout=f"zellij {version}\n", stderr=""),
    )


@pytest.mark.parametrize(("espace", "cle"), [(True, "tui_zellij_trop_ancien"),
                                              (False, "immersive_zellij_trop_ancien")])
def test_tui_et_immersive_refusent_une_version_trop_ancienne(
    monkeypatch: pytest.MonkeyPatch, espace: bool, cle: str,
) -> None:
    _zellij_en_version(monkeypatch, "0.44.3")
    with pytest.raises(RuntimeError) as refus:
        immersive.verifier(espace=espace)
    assert str(refus.value) == _(cle, version="0.44.3", minimum="0.45.1")


def test_tui_demarre_avec_0_45_1(monkeypatch: pytest.MonkeyPatch) -> None:
    _zellij_en_version(monkeypatch, "0.45.1")
    assert immersive.verifier(espace=True) == "/usr/bin/zellij"
