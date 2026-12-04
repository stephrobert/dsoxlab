"""Validation protégée : le verdict dit « déclaré » ou « rejoué » (ADR-0015, point 10).

La CLI ne promet jamais plus que ce que le serveur a vérifié : seule une réponse
qui porte ``evidence: replayed`` s'affiche « rejoué ». Une mention absente ou
inconnue (serveur plus ancien, valeur inattendue) vaut « déclaré ».
"""

from __future__ import annotations

from typing import Any

import pytest

from dsoxlab.cli import protegee
from dsoxlab.i18n import _


@pytest.fixture
def notes(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    vues: list[str] = []
    monkeypatch.setattr(protegee, "note", vues.append)
    for nom in ("info", "success", "error"):
        monkeypatch.setattr(protegee, nom, lambda _m: None)
    return vues


def _verdict(rep: dict[str, Any]) -> None:
    protegee._dire_le_verdict("epreuve", {"verdict": "passed", **rep}, 100, 100, ())


@pytest.mark.parametrize("evidence", [None, "declared", "Replayed", "autre"])
def test_sans_rejeu_le_resultat_est_declare(notes: list[str], evidence: str | None) -> None:
    _verdict({} if evidence is None else {"evidence": evidence})
    assert _("protege_limite") in notes
    assert _("protege_preuve_rejouee") not in notes


def test_un_rejeu_serveur_s_affiche_rejoue(notes: list[str]) -> None:
    _verdict({"evidence": "replayed"})
    assert _("protege_preuve_rejouee") in notes
    assert _("protege_limite") not in notes
