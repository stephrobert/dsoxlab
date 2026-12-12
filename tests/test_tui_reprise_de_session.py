"""`dsoxlab tui` reprend la session de l'espace déjà ouverte au lieu d'en ouvrir une nouvelle (#468).

Mesuré le 2026-12-12 en 0.13.4 : fermer le terminal laisse la session Zellij en arrière-plan, avec
l'onglet du lab en cours. Relancer `dsoxlab tui` ouvrait une seconde session : l'onglet du lab
restait dans la première, invisible, et les sessions s'accumulaient.
"""
from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

import pytest

from dsoxlab.services import workspace

LISTE = (
    "brave-viola [Created 2h 3m ago] \n"
    "dsoxlab-ancien [Created 1day ago] \n"
    "dsoxlab [Created 12m ago] \n"
)


@pytest.mark.parametrize(("liste", "etat"), [
    (LISTE, "vivante"),
    ("dsoxlab [Created 3h ago] (EXITED - attach to resurrect)\n", "morte"),
    ("brave-viola [Created 2h ago] \ndsoxlab-ancien [Created 1day ago] \n", "absente"),
    ("", "absente"),
    ("No active zellij sessions found.\n", "absente"),
])
def test_l_etat_de_la_session_de_l_espace(liste: str, etat: str) -> None:
    assert workspace.etat_de_la_session(liste, workspace.SESSION_ESPACE) == etat


class _Zellij:
    """Remplace subprocess.run : répond à list-sessions, note les commandes lancées."""

    def __init__(self, liste: str) -> None:
        self.liste = liste
        self.lancees: list[list[str]] = []

    def __call__(self, argv: list[str], **_kw: Any) -> subprocess.CompletedProcess[str]:
        self.lancees.append(list(argv))
        sortie = self.liste if argv[1:2] == ["list-sessions"] else ""
        return subprocess.CompletedProcess(argv, 0, stdout=sortie, stderr="")


def _lancer(monkeypatch: pytest.MonkeyPatch, liste: str) -> _Zellij:
    zellij = _Zellij(liste)
    monkeypatch.setattr(workspace.subprocess, "run", zellij)
    workspace._dashboard_session("zellij", Path("/plugin.wasm"), {}, "demo", "", "labs", "")
    return zellij


def test_une_session_vivante_est_rattachee(monkeypatch: pytest.MonkeyPatch) -> None:
    zellij = _lancer(monkeypatch, LISTE)
    assert zellij.lancees[-1] == ["zellij", "attach", "dsoxlab"]
    assert not any("--new-session-with-layout" in a for a in zellij.lancees)


def test_sans_session_l_espace_s_ouvre_dans_une_session_nommee(monkeypatch: pytest.MonkeyPatch) -> None:
    zellij = _lancer(monkeypatch, "brave-viola [Created 2h ago] \n")
    derniere = zellij.lancees[-1]
    assert "--new-session-with-layout" in derniere, derniere
    assert derniere[derniere.index("--session") + 1] == "dsoxlab"
    assert "--layout" not in derniere, "avec --session, --layout ajoute un onglet à une session existante"


def test_une_session_morte_est_remplacee_et_jamais_reutilisee(monkeypatch: pytest.MonkeyPatch) -> None:
    zellij = _lancer(monkeypatch, "dsoxlab [Created 3h ago] (EXITED - attach to resurrect)\n")
    assert ["zellij", "delete-session", "dsoxlab"] in zellij.lancees
    assert "--new-session-with-layout" in zellij.lancees[-1]
    assert ["zellij", "attach", "dsoxlab"] not in zellij.lancees
