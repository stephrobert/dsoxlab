"""Ce qu'un tableau de bord a le droit de montrer de l'historique d'un lab.

``scores --json`` et ``export`` portent des identifiants, des notes et des
critères même quand l'auteur du lab a décidé de n'en rien dire pendant une
épreuve : les brancher tels quels sur une interface ferait fuiter ce que
``check`` retient. Cette projection est calculée côté moteur, selon la
politique EFFECTIVE du lab, et c'est elle seule qu'une interface lit.

Règles, dans l'ordre :

- politique ``verdict`` (épreuve) : le verdict de la dernière tentative et rien
  d'autre. Ni note, ni critère, ni historique, ni libellé, ni nombre de
  tentatives : chacun révélerait où l'on en est ;
- sinon, l'historique complet des notes, la dernière tentative avec ses
  critères, et l'observation que la politique autorise (première ligne ou rien,
  jamais plus que ce que ``check --json`` rend) ;
- une ligne écrite avant que les critères soient consignés rend
  ``criteria: null`` : inconnu n'est ni vide ni réussi.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ..models import LabDefinition
from ..sessions.store import get_results
from .politique_affichage import libelle_du_test, observation_exportee
from .progress_service import blocages_de_ligne, exam_verdict
from .tentative import criteres_de_ligne

SCHEMA = 1
#: Tentatives rendues : de quoi tracer une courbe, sans transformer une
#: interface en lecteur de base de données.
HISTORIQUE_MAX = 20


def _statut(row: dict[str, Any]) -> str:
    total = int(row["total_tests"])
    if total <= 0:
        return "not_measured"
    return "passed" if int(row["passed_tests"]) >= total else "failed"


def _verdict(lab: LabDefinition, row: dict[str, Any]) -> bool | None:
    """Réussi ou non, au sens de l'épreuve. ``None`` : rien à en dire."""
    if lab.exam_passing_score > 0:
        return exam_verdict(
            int(row["score"]), int(row["max_score"]), lab.exam_passing_score,
            blocages_de_ligne(row),
        )
    statut = _statut(row)
    return None if statut == "not_measured" else statut == "passed"


def _critere(lab: LabDefinition, brut: dict[str, Any], politique: str) -> dict[str, Any]:
    identifiant = brut["id"]
    return {
        "id": identifiant,
        "label": lab.libelle_de_critere(identifiant) or libelle_du_test(identifiant),
        "state": brut["state"],
        "mention": brut["mention"],
        "observation": observation_exportee(brut["author_message"], politique),
    }


def projection(root: Path, lab: LabDefinition) -> dict[str, Any]:
    """Le document que lit l'onglet Résultats."""
    return projection_from_rows(lab, get_results(root, lab_id=lab.id, limit=HISTORIQUE_MAX))


def projection_from_rows(lab: LabDefinition, lignes: list[dict[str, Any]]) -> dict[str, Any]:
    """Apply the same feedback policy to recent attempts, newest first."""
    politique = lab.feedback_policy
    base: dict[str, Any] = {
        "schema": SCHEMA,
        "lab": lab.id,
        "policy": politique,
        "exam_passing_score": lab.exam_passing_score or None,
    }
    if not lignes:
        return {**base, "state": "none", "attempts": [], "best": None, "last": None}
    derniere = lignes[0]
    if politique == "verdict":
        return {
            **base, "state": "withheld", "attempts": [], "best": None,
            "last": {"verdict": _verdict(lab, derniere)},
        }
    criteres = criteres_de_ligne(derniere)
    meilleur = max(lignes, key=lambda r: (int(r["score"]) * 1000) // max(int(r["max_score"]), 1))
    return {
        **base,
        "state": "measured",
        "attempts": [
            {
                "at": r["validated_at"],
                "score": int(r["score"]),
                "max": int(r["max_score"]),
                "passed": int(r["passed_tests"]),
                "total": int(r["total_tests"]),
                "hints_used": int(r["hints_used"]),
            }
            for r in lignes
        ],
        "best": {"score": int(meilleur["score"]), "max": int(meilleur["max_score"])},
        "last": {
            "status": _statut(derniere),
            "score": int(derniere["score"]),
            "max": int(derniere["max_score"]),
            "passed": int(derniere["passed_tests"]),
            "total": int(derniere["total_tests"]),
            "verdict": _verdict(lab, derniere) if lab.exam_passing_score > 0 else None,
            "criteria": None if criteres is None
            else [_critere(lab, c, politique) for c in criteres],
        },
    }
