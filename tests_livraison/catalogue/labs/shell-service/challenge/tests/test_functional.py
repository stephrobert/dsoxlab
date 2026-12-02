"""Tests du lab shell-service.

Lab du catalogue de test de livraison de dsoxlab (`scripts/e2e-livraison.py`).
"""

from __future__ import annotations

import urllib.request

from conftest import exiger_workdir, message, workdir_lab

TRAVAIL = workdir_lab(__file__)


def test_la_fixture_est_copiee() -> None:
    exiger_workdir(TRAVAIL, "shell-service")
    assert (TRAVAIL / "consigne.txt").is_file(), message(
        en="consigne.txt was not copied.", fr="consigne.txt n'a pas été copiée."
    )


def test_le_service_sert_le_jeton() -> None:
    with urllib.request.urlopen("http://127.0.0.1:18380/jeton.txt", timeout=10) as reponse:
        jeton = reponse.read().decode().strip()
    assert jeton == "e2e-livraison", message(
        en=f"The service serves {jeton!r}.", fr=f"Le service sert {jeton!r}."
    )


def test_la_reponse_est_le_jeton() -> None:
    exiger_workdir(TRAVAIL, "shell-service")
    reponse = TRAVAIL / "reponse.txt"
    assert reponse.is_file() and reponse.read_text().strip() == "e2e-livraison", message(
        en="reponse.txt does not hold the token.",
        fr="reponse.txt ne contient pas le jeton.",
    )
