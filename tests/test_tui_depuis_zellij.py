"""`dsoxlab tui` lancé depuis une session Zellij rejoint l'espace au lieu de refuser (#475).

Mesuré en 0.13.5 : le refus « Quittez la session Zellij actuelle » tombait dès que la variable
ZELLIJ était posée, avant même de regarder si l'espace était ouvert. Depuis la session `dsoxlab`
elle-même, l'espace déjà sous les yeux, `dsoxlab tui` était refusé ; depuis une autre session, il
fallait la quitter. Le tutoriel vidéo v2 documentait ce refus au lieu de le voir corrigé.

`zellij action switch-session` existe en 0.44.3, 0.45.1 (version épinglée) et 0.46.1, pas en
0.43.1 : un échec retombe donc sur le refus d'avant, jamais sur une trace.
"""
from __future__ import annotations

import shutil
import subprocess
from typing import Any

import pytest

from dsoxlab.i18n import _
from dsoxlab.services import workspace

VIVANTE = "brave-viola [Created 2h ago] \ndsoxlab [Created 12m ago] \n"
ABSENTE = "brave-viola [Created 2h ago] \n"


class _Zellij:
    """Remplace subprocess.run : répond à list-sessions, note les commandes, échoue sur demande."""

    def __init__(self, liste: str, *, bascule_ok: bool = True) -> None:
        self.liste = liste
        self.bascule_ok = bascule_ok
        self.lancees: list[list[str]] = []

    def __call__(self, argv: list[str], **_kw: Any) -> subprocess.CompletedProcess[str]:
        self.lancees.append(list(argv))
        if argv[1:2] == ["list-sessions"]:
            return subprocess.CompletedProcess(argv, 0, stdout=self.liste, stderr="")
        code = 0 if self.bascule_ok or argv[1:3] != ["action", "switch-session"] else 1
        return subprocess.CompletedProcess(argv, code, stdout="", stderr="")


@pytest.fixture
def dans_zellij(monkeypatch: pytest.MonkeyPatch):
    def poser(session: str, zellij: _Zellij) -> _Zellij:
        monkeypatch.setenv("ZELLIJ", "0")
        monkeypatch.setenv("ZELLIJ_SESSION_NAME", session)
        monkeypatch.delenv(workspace.immersive.VARIABLE_FICHIER_DISPOSITION, raising=False)
        monkeypatch.setattr(shutil, "which", lambda _nom: "zellij")
        monkeypatch.setattr(workspace.subprocess, "run", zellij)
        return zellij
    return poser


def test_depuis_une_autre_session_tui_bascule_sur_l_espace_ouvert(dans_zellij) -> None:
    zellij = dans_zellij("brave-viola", _Zellij(VIVANTE))
    workspace.ouvrir()
    assert ["zellij", "action", "switch-session", "dsoxlab"] in zellij.lancees
    assert not any("--new-session-with-layout" in a for a in zellij.lancees)


def test_depuis_l_espace_lui_meme_tui_ramene_au_tableau_de_bord(dans_zellij) -> None:
    zellij = dans_zellij("dsoxlab", _Zellij(VIVANTE))
    workspace.ouvrir()
    assert ["zellij", "action", "go-to-tab", "1"] in zellij.lancees
    assert not any(a[1:3] == ["action", "switch-session"] for a in zellij.lancees)


def test_sans_espace_ouvert_le_refus_dit_quoi_faire(dans_zellij) -> None:
    dans_zellij("brave-viola", _Zellij(ABSENTE))
    with pytest.raises(RuntimeError) as refus:
        workspace.ouvrir()
    assert str(refus.value) == _("tui_nested_sans_espace")


def test_une_bascule_impossible_retombe_sur_le_refus(dans_zellij) -> None:
    dans_zellij("brave-viola", _Zellij(VIVANTE, bascule_ok=False))
    with pytest.raises(RuntimeError) as refus:
        workspace.ouvrir()
    assert str(refus.value) == _("tui_nested")
