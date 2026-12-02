"""Tests du lab vm-machine.

Lab du catalogue de test de livraison de dsoxlab (`scripts/e2e-livraison.py`).
"""

from __future__ import annotations

from conftest import message


def test_nom_complet(host) -> None:
    """Le FQDN est le nom déclaré, sans domaine doublé (dsoxlab#413)."""
    nom = host.check_output("hostname -f").strip()
    assert nom == "e2e-cible.lab", message(
        en=f"hostname -f answers {nom}, expected e2e-cible.lab.",
        fr=f"hostname -f répond {nom}, attendu e2e-cible.lab.",
    )


def test_socle_et_setup(host) -> None:
    assert host.file("/etc/dsoxlab-e2e/socle").exists, message(
        en="The catalogue baseline was not applied.",
        fr="Le socle du catalogue n'a pas été posé.",
    )
    assert host.file("/etc/dsoxlab-e2e/setup").exists, message(
        en="setup.yaml did not run.", fr="setup.yaml n'a pas été joué."
    )
    assert host.sysctl("vm.swappiness") == 17, message(
        en="vm.swappiness is not 17: the collection task did not run.",
        fr="vm.swappiness ne vaut pas 17 : la tâche de la collection n'a pas tourné.",
    )


def test_reponse_ecrite(host) -> None:
    fichier = host.file("/srv/e2e/reponse")
    assert fichier.exists and fichier.content_string.strip() == "livraison", message(
        en="/srv/e2e/reponse does not hold livraison.",
        fr="/srv/e2e/reponse ne contient pas livraison.",
    )
