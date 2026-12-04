"""Validation protégée : après une coupure, `evaluate` renvoie le MÊME document.

Si le serveur a noté mais que sa réponse s'est perdue, un document recollecté
porterait un autre ``operationId`` et une autre date : le serveur le refuserait
comme une seconde évaluation de la tentative (409), au lieu de rendre le même
résultat. Le défaut a été trouvé en relisant le POC le 2026-12-04.
"""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from dsoxlab.services import validation_protegee as vp


@pytest.fixture
def lab(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Any:
    monkeypatch.setattr(vp, "repertoire_etat", lambda root, lab_id: tmp_path / "etat" / lab_id)
    etat = tmp_path / "etat" / "epreuve"
    etat.mkdir(parents=True)
    (etat / vp.FICHIER_TENTATIVE).write_text(
        json.dumps({"attempt_id": "7ae1c9ed-05da-43c4-9ff1-51f68a5f1af4", "expires_at": 1}),
        encoding="utf-8",
    )
    return SimpleNamespace(id="epreuve")


DOC = {
    "schema": "dsoxlab-observations", "version": 1, "attempt_id": "7ae1c9ed-05da-43c4-9ff1-51f68a5f1af4",
    "operationId": "0b5b1d2e-3c4f-4a5b-8c6d-7e8f9a0b1c2d", "collected_at": "2026-12-04T09:00:00Z",
    "observations": {"travail": {"kind": "files", "root": "workdir", "files": {"é.txt": {"type": "file", "mode": "0600"}},
                                 "truncated": False}},
}


def test_sans_envoi_precedent_rien_n_est_en_attente(lab: Any, tmp_path: Path) -> None:
    assert vp.document_en_attente(tmp_path, lab) is None


def test_le_document_garde_se_renvoie_a_l_octet_pres(lab: Any, tmp_path: Path) -> None:
    vp.garder_document(tmp_path, lab, DOC)
    relu = vp.document_en_attente(tmp_path, lab)
    assert relu is not None
    # Le serveur reconnaît un renvoi par l'operationId ET l'empreinte du corps.
    assert json.dumps(relu, ensure_ascii=False) == json.dumps(DOC, ensure_ascii=False)


def test_garder_le_document_ne_perd_pas_la_tentative(lab: Any, tmp_path: Path) -> None:
    vp.garder_document(tmp_path, lab, DOC)
    tentative = vp.lire_tentative(tmp_path, lab)
    assert tentative is not None
    assert tentative.attempt_id == DOC["attempt_id"]


def test_apres_un_422_la_prochaine_evaluation_recollecte(lab: Any, tmp_path: Path) -> None:
    vp.garder_document(tmp_path, lab, DOC)
    vp.oublier_document(tmp_path, lab)
    assert vp.document_en_attente(tmp_path, lab) is None
    assert vp.lire_tentative(tmp_path, lab) is not None


def test_clore_la_tentative_oublie_aussi_le_document(lab: Any, tmp_path: Path) -> None:
    vp.garder_document(tmp_path, lab, DOC)
    vp.clore_tentative(tmp_path, lab)
    assert vp.document_en_attente(tmp_path, lab) is None
    assert vp.lire_tentative(tmp_path, lab) is None
