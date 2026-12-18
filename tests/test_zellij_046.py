"""Zellij 0.46.1 installé par `doctor --fix`, et nommé par `support` (#498).

Sur Zellij 0.45.1, un panneau demandé depuis une disposition faite seulement de
plugins reçoit un identifiant mais n'apparaît jamais : traces Ansible, contrôle
d'installation, rapport de diagnostic, connexion et ajout de catalogue ne
s'ouvraient pas dans l'espace de formation. Reproduit hors de dsoxlab par un
contributeur sur WSL2 et sur une Ubuntu 26.04 native, corrigé en 0.46.1
(zellij-org/zellij#5650). Le plugin, compilé contre zellij-tile 0.44.3, tourne
sur la 0.46.1 du poste de développement.

Le rapport `support` ne nommait pas la version de Zellij : c'est elle qui a
manqué pour diagnostiquer ce cas.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from dsoxlab.services import support
from dsoxlab.services.doctor_controles.remedes import VERSION_ZELLIJ


def test_doctor_installe_zellij_0_46_1() -> None:
    assert VERSION_ZELLIJ == "0.46.1"


def test_le_rapport_support_nomme_la_version_de_zellij(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(support.shutil, "which", lambda nom: f"/usr/bin/{nom}")
    monkeypatch.setattr(
        support.subprocess, "run",
        lambda commande, **_: SimpleNamespace(returncode=0, stdout=f"{commande[0]} 9.9.9\n", stderr=""),
    )

    rapport = support.collecter()

    assert rapport["outils"].get("zellij") == "zellij 9.9.9"
