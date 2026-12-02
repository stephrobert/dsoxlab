"""Tests du lab shell-variante.

Lab du catalogue de test de livraison de dsoxlab (`scripts/e2e-livraison.py`).
"""

from __future__ import annotations

from conftest import exiger_workdir, message, workdir_lab

TRAVAIL = workdir_lab(__file__)


def test_la_reponse_est_ecrite() -> None:
    exiger_workdir(TRAVAIL, "shell-variante")
    reponse = TRAVAIL / "reponse.txt"
    assert reponse.is_file() and reponse.read_text().strip() == "variante", message(
        en="reponse.txt does not hold variante.",
        fr="reponse.txt ne contient pas variante.",
    )
