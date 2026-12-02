"""`infra origin --all` sur une machine neuve sort en 0, en texte comme en JSON.

Trouvé par le test de livraison le 2026-12-02 : sans aucune ressource
consignée, la sortie texte disait « rien de consigné » et sortait en 0, la
sortie JSON rendait `resources: []` et sortait en 1. Un programme qui lit le
JSON concluait à une panne là où il n'y avait qu'une machine neuve. Seule une
ressource nommée et inconnue est un échec.
"""

from __future__ import annotations

import json

import pytest
from typer.testing import CliRunner

from dsoxlab.cli import app
from dsoxlab.services import provenance

runner = CliRunner()


@pytest.fixture(autouse=True)
def _aucune_origine(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(provenance, "toutes_les_origines", lambda: [])
    monkeypatch.setattr(provenance, "chercher", lambda ressource, provider=None: [])


def test_all_json_sans_rien_sort_en_zero() -> None:
    resultat = runner.invoke(app, ["infra", "origin", "--all", "--json"])
    assert resultat.exit_code == 0, resultat.output
    assert json.loads(resultat.stdout)["resources"] == []


def test_all_texte_sans_rien_sort_en_zero() -> None:
    assert runner.invoke(app, ["infra", "origin", "--all"]).exit_code == 0


def test_une_ressource_nommee_inconnue_reste_un_echec_en_json() -> None:
    resultat = runner.invoke(app, ["infra", "origin", "inconnue", "--json"])
    assert resultat.exit_code == 1
    assert json.loads(resultat.stdout)["resources"] == []
