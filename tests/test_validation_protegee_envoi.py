"""Envoi des mesures : route du lab, renvoi à l'identique, résultat affiché."""

from __future__ import annotations

import io
import json
import urllib.error
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from dsoxlab.cli import protegee
from dsoxlab.reporting.console import console
from dsoxlab.services import validation_protegee as vp
from dsoxlab.sync import ErreurPortail, jetons

PORTAIL = SimpleNamespace(identite=None, api="https://portail.example.org")


def _session() -> jetons.Session:
    return jetons.Session("https://id.example.org", "jeton", datetime.now(UTC) + timedelta(hours=1))


def test_envoi_sur_la_route_du_lab(monkeypatch: pytest.MonkeyPatch) -> None:
    vues: list[Any] = []
    monkeypatch.setattr(vp.sync_service, "session_valide", lambda _c: _session())
    monkeypatch.setattr(vp.transport, "ouvrir", lambda r, _d: vues.append(r) or (200, b'{"score": 50}'))

    assert vp.envoyer(PORTAIL, "defi-1", {"lab": "defi-1"}) == (200, {"score": 50})
    assert vues[0].full_url == "https://portail.example.org/v1/challenges/defi-1/envois"
    assert json.loads(vues[0].data) == {"lab": "defi-1"}


@pytest.mark.parametrize(("code", "corps", "attendu"), [
    (429, {"erreur": {"code": "quota", "retry_after": 90}}, ("quota", "90")),
    (409, {"erreur": {"code": "lab_a_mettre_a_jour"}}, ("lab_a_mettre_a_jour", "")),
])
def test_les_refus_du_serveur(monkeypatch: pytest.MonkeyPatch, code: int, corps: dict[str, Any],
                              attendu: tuple[str, str]) -> None:
    def refuser(requete: Any, _delai: float) -> Any:
        raise urllib.error.HTTPError(requete.full_url, code, "", {}, io.BytesIO(json.dumps(corps).encode()))

    monkeypatch.setattr(vp.sync_service, "session_valide", lambda _c: _session())
    monkeypatch.setattr(vp.transport, "ouvrir", refuser)
    with pytest.raises(ErreurPortail) as vu:
        vp.envoyer(PORTAIL, "defi-1", {})
    assert (vu.value.code, vu.value.detail) == attendu


def test_memes_mesures_meme_document_jusqu_a_la_note(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(vp, "repertoire_etat", lambda _r, lab_id: tmp_path / lab_id)
    lab = SimpleNamespace(id="defi-1")

    def doc(op: str, mesure: int) -> dict[str, Any]:
        return {"catalog": "c", "lab": "defi-1", "lab_digest": "d", "operationId": op,
                "observations": {"mesures": mesure}}

    assert vp.a_envoyer(tmp_path, lab, doc("a", 1))["operationId"] == "a"
    assert vp.a_envoyer(tmp_path, lab, doc("b", 1))["operationId"] == "a"
    assert vp.a_envoyer(tmp_path, lab, doc("c", 2))["operationId"] == "c"
    vp.oublier_envoi(tmp_path, lab)
    assert vp.a_envoyer(tmp_path, lab, doc("d", 2))["operationId"] == "d"


def test_le_resultat_dit_chaque_critere_dans_la_langue() -> None:
    reponse = {
        "score": 50, "tier": 750, "points": 375, "best": {"points": 750}, "rank": 4,
        "criteria": [{"id": "a", "label": {"fr": "Version [2]", "en": "Version"}, "passed": True},
                     {"id": "b", "label": {"en": "Mail"}, "passed": False}],
        "conditions": [],
    }
    with console.capture() as capture:
        protegee._dire_le_resultat(reponse, "fr")
    sortie = capture.get()

    assert "✔ Version [2]" in sortie
    assert "✘ Mail" in sortie
    assert "375" in sortie
