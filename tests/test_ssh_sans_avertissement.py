"""Une connexion aux machines d'un lab n'affiche plus « Permanently added » (issue #532).

Les machines de lab sont recréées à chaque cycle : leur clé change, donc
dsoxlab ne la retient pas (``UserKnownHostsFile /dev/null``). Conséquence,
OpenSSH annonçait à CHAQUE connexion « Warning: Permanently added … to the
list of known hosts ». ``LogLevel ERROR`` le fait taire sans masquer les
vraies erreurs (connexion refusée, clé refusée), qui sont de niveau ERROR.

Les contrôles passent par OpenSSH lui-même : ``ssh -G`` rend la configuration
qu'il appliquerait, et une vraie connexion refusée montre que l'erreur reste.
"""
from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

import pytest

from dsoxlab.infra import inventory as inv
from dsoxlab.models.repo import InfraDefinition, RepoMetadata


def _repo(tmp_path: Path) -> RepoMetadata:
    return RepoMetadata(id="demo", category="demo", infra=InfraDefinition(provider="kvm"), path=tmp_path)


def _inventaire(ip: str = "127.0.0.1") -> dict[str, Any]:
    return {
        "all": {
            "children": {
                "labenv": {
                    "hosts": {
                        "web1.lab": {
                            "ansible_host": ip,
                            "ansible_user": "ansible",
                            "ansible_ssh_private_key_file": "/nulle/part/id_ed25519",
                        }
                    }
                }
            }
        }
    }


def _config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    return inv.write_ssh_config(_inventaire(), _repo(tmp_path))


def _effectif(*args: str) -> dict[str, str]:
    sortie = subprocess.run(["ssh", "-G", *args], check=True, capture_output=True, text=True).stdout
    return dict(ligne.split(" ", 1) for ligne in sortie.splitlines() if " " in ligne)


def test_le_ssh_config_genere_fait_taire_l_avertissement(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    effectif = _effectif("-F", str(_config(tmp_path, monkeypatch)), "web1.lab")
    assert effectif["loglevel"] == "ERROR"
    # Ce qui justifie la clé non retenue ne change pas.
    assert effectif["userknownhostsfile"] == "/dev/null"
    assert effectif["stricthostkeychecking"] == "false"


def test_une_connexion_refusee_reste_affichee(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    config = _config(tmp_path, monkeypatch)
    # Port 1 de la boucle locale : rien n'y écoute, la connexion est refusée
    # sans quitter la machine.
    resultat = subprocess.run(
        ["ssh", "-F", str(config), "-p", "1", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5", "web1.lab", "true"],
        capture_output=True, text=True, timeout=30, check=False,
    )
    assert resultat.returncode == 255
    assert "Connection refused" in resultat.stderr


def _faux_terraform(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(inv, "read_terraform_outputs", lambda repo_meta: {})
    monkeypatch.setattr(inv, "build_inventory", lambda repo_meta, **_: _inventaire("10.10.20.12"))
    monkeypatch.setattr(inv, "bastion_info", lambda outputs, repo_meta=None: None)


def _options(commande: list[str]) -> list[str]:
    """Les options de la commande ssh, sans la destination finale."""
    assert commande[0] == "ssh"
    return commande[1:-1]


def test_la_session_ssh_d_un_role_fait_taire_l_avertissement(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from dsoxlab.runtimes.vm import VmRuntime

    _faux_terraform(monkeypatch)
    monkeypatch.setattr(VmRuntime, "_repo_meta", lambda self, lab: _repo(tmp_path))
    spec = VmRuntime().host_session_spec(None, "web1.lab")  # type: ignore[arg-type]
    assert _effectif(*_options(spec.command), "ansible@10.10.20.12")["loglevel"] == "ERROR"


def test_dsoxlab_ssh_fait_taire_l_avertissement(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from dsoxlab.cli import infrastructure
    from dsoxlab.models.repo import HostDefinition

    _faux_terraform(monkeypatch)
    repo = _repo(tmp_path)
    repo.infra.hosts = [HostDefinition(name="web1.lab")]
    monkeypatch.setattr(infrastructure, "_root", lambda lab_home: tmp_path)
    monkeypatch.setattr(infrastructure, "_read_repo", lambda root: repo)
    vu: list[list[str]] = []

    def exec_factice(programme: str, argv: list[str]) -> None:
        vu.append(argv)

    monkeypatch.setattr(infrastructure.os, "execvp", exec_factice)
    infrastructure.ssh_cmd("web1")
    assert _effectif(*_options(vu[0]), "ansible@10.10.20.12")["loglevel"] == "ERROR"
