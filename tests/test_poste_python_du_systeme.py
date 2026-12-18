"""Le playbook du poste tourne avec le Python du système, jamais avec celui du venv (#508).

dsoxlab met le `bin/` de son venv en tête du PATH pour qu'ansible-runner trouve
`ansible-playbook`. Avec `ansible_python_interpreter: auto_silent`, la
découverte d'Ansible cherchait `python3.14` par ce PATH et prenait le Python du
venv. Les modules tournaient alors en root avec lui, et Python écrivait son
cache en root dans le venv : la réinstallation suivante de dsoxlab échouait à
mi-chemin et supprimait la commande. Mesuré le 2026-12-18 sur une Ubuntu 26.04
neuve : 18 fichiers root après `doctor --fix`, 0 avec le Python du système.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from dsoxlab.infra.ansible import _env_overrides
from dsoxlab.templates import template_root


def _vars_du_poste() -> dict[str, object]:
    jeu = yaml.safe_load((template_root() / "ansible" / "poste.yml").read_text(encoding="utf-8"))
    return dict(jeu[0]["vars"])


def test_le_playbook_du_poste_nomme_le_python_du_systeme() -> None:
    assert _vars_du_poste()["ansible_python_interpreter"] == "/usr/bin/python3"


def test_le_venv_reste_en_tete_du_path_d_ansible(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Le piège existe toujours : c'est pourquoi l'interpréteur est nommé.

    Si ce test tombe, la cause a disparu et le commentaire de poste.yml est à revoir.
    """
    monkeypatch.setenv("PATH", "/usr/bin")
    binaire = tmp_path / "venv" / "bin" / "ansible-playbook"
    assert _env_overrides(str(binaire))["PATH"].split(":")[0] == str(binaire.parent)
