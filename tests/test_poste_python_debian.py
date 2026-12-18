"""Le playbook du poste déclare ses dépôts même sans `python3-debian` (#507).

`ansible.builtin.deb822_repository` a besoin de la bibliothèque `python3-debian`
sur l'hôte. Une Ubuntu 26.04 neuve ne la porte pas : `doctor --fix --all`
s'arrêtait sur « python3-debian is not installed, and install_python_debian is
False », et ni Docker, ni Terraform, ni Incus ne s'installaient. Mesuré le
2026-12-18 dans une VM Incus `images:ubuntu/26.04`.

Chaque tâche du module doit donc demander au module de l'installer lui-même.
"""

from __future__ import annotations

from typing import Any

import yaml

from dsoxlab.templates import template_root

MODULE = "ansible.builtin.deb822_repository"


def _taches(noeud: Any) -> list[dict[str, Any]]:
    """Toutes les tâches du playbook, y compris celles des blocs imbriqués."""
    trouvees: list[dict[str, Any]] = []
    if isinstance(noeud, list):
        for element in noeud:
            trouvees.extend(_taches(element))
    elif isinstance(noeud, dict):
        if "name" in noeud and "hosts" not in noeud:
            trouvees.append(noeud)
        for cle in ("tasks", "block", "rescue", "always", "handlers"):
            trouvees.extend(_taches(noeud.get(cle)))
    return trouvees


def _declarations_de_depot() -> list[dict[str, Any]]:
    jeu = yaml.safe_load((template_root() / "ansible" / "poste.yml").read_text(encoding="utf-8"))
    return [t for t in _taches(jeu) if MODULE in t]


def test_le_playbook_declare_bien_des_depots_deb822() -> None:
    """Sans lui, le test suivant passerait sur une liste vide."""
    assert len(_declarations_de_depot()) >= 3


def test_chaque_depot_deb822_installe_python3_debian_si_besoin() -> None:
    oublis = [t["name"] for t in _declarations_de_depot() if t[MODULE].get("install_python_debian") is not True]
    assert not oublis, oublis
