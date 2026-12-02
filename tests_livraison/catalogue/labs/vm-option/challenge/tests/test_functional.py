"""Tests du lab vm-option.

Lab du catalogue de test de livraison de dsoxlab (`scripts/e2e-livraison.py`).
"""

from __future__ import annotations

from conftest import lab_host, message


def test_setup_sur_l_hote_optionnel() -> None:
    option = lab_host("e2e-option.lab")
    assert option.file("/etc/dsoxlab-e2e/option").exists, message(
        en="setup.yaml did not reach the optional host.",
        fr="setup.yaml n'a pas atteint l'hôte optionnel.",
    )


def test_reponse_sur_l_hote_optionnel() -> None:
    fichier = lab_host("e2e-option.lab").file("/srv/e2e/option")
    assert fichier.exists and fichier.content_string.strip() == "option", message(
        en="/srv/e2e/option does not hold option.",
        fr="/srv/e2e/option ne contient pas option.",
    )
