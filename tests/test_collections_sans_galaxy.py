"""Installer les collections d'un catalogue quand Galaxy est en panne (issue #538).

Le 2026-12-26 au soir, galaxy.ansible.com répondait 503. `doctor --fix`
échouait alors sur l'installation des collections, et tout ce qui suit en
dépend : sur un poste neuf, aucun lab `vm` ne se jouait, et le test de
livraison de la 0.13.14 sortait rouge sur huit étapes.

Mesuré pendant la panne : une collection déclarée par son dépôt Git
(`type: git`, sur un tag) s'installe sans Galaxy, pourvu que ses dépendances
soient déclarées de la même façon. Le catalogue fournit donc un
`requirements.git.yml` à côté de son `requirements.yml`, au format
d'ansible-galaxy. `doctor --fix` essaie d'abord Galaxy, et ne joue ce repli que
si l'installation échoue.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from dsoxlab.cli import diagnostic
from dsoxlab.services import collections_ansible, doctor
from dsoxlab.services.doctor_controles.modele import Fix, _fix
from dsoxlab.utils.shell import CommandResult


def _ecrire(chemin: Path, contenu: str) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(contenu, encoding="utf-8")


def _rien_d_installe(monkeypatch: pytest.MonkeyPatch) -> None:
    def faux_run(cmd: list[str], **kwargs: object) -> CommandResult:
        return CommandResult(returncode=0, stdout=json.dumps({}), stderr="")

    monkeypatch.setattr(collections_ansible, "run_command", faux_run)


def _catalogue(racine: Path, *, repli: bool) -> None:
    _ecrire(
        racine / "requirements.yml",
        "collections:\n  - name: ansible.posix\n    version: \"2.2.2\"\n",
    )
    if repli:
        _ecrire(
            racine / "requirements.git.yml",
            "collections:\n"
            "  - name: https://github.com/ansible-collections/ansible.posix.git\n"
            "    type: git\n"
            "    version: \"2.2.2\"\n",
        )


# ── Ce que doctor propose ──────────────────────────────────────────────────


def test_le_repli_git_du_catalogue_accompagne_l_installation_depuis_galaxy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _catalogue(tmp_path, repli=True)
    _rien_d_installe(monkeypatch)

    check = doctor._check_collections(tmp_path)

    assert check.fix is not None
    assert check.fix.commands == (
        ("ansible-galaxy", "collection", "install", "-r", str(tmp_path / "requirements.yml")),
    )
    assert check.fix.repli == (
        ("ansible-galaxy", "collection", "install", "-r",
         str(tmp_path / "requirements.git.yml")),
    )


def test_sans_fichier_de_repli_rien_ne_change(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _catalogue(tmp_path, repli=False)
    _rien_d_installe(monkeypatch)

    check = doctor._check_collections(tmp_path)

    assert check.fix is not None
    assert check.fix.repli == ()


def test_le_repli_seul_ne_tient_pas_lieu_de_declaration(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Sans `requirements.yml`, Galaxy n'a rien à installer : pas de repli non plus."""
    _ecrire(
        tmp_path / "labs/l1/setup.yaml",
        "- hosts: lab_target\n  tasks:\n    - name: x\n      ansible.posix.sysctl:\n"
        "        name: a\n        value: '1'\n",
    )
    _ecrire(tmp_path / "requirements.git.yml", "collections: []\n")
    _rien_d_installe(monkeypatch)

    check = doctor._check_collections(tmp_path)

    assert check.fix is not None
    assert check.fix.repli == ()


# ── Ce que doctor --fix joue ───────────────────────────────────────────────


def _commandes_jouees(
    monkeypatch: pytest.MonkeyPatch, codes: dict[str, int]
) -> list[str]:
    jouees: list[str] = []

    def faux_run(cmd: list[str], **kwargs: object) -> CommandResult:
        jouees.append(cmd[-1])
        return CommandResult(returncode=codes[cmd[-1]], stdout="", stderr="")

    monkeypatch.setattr(diagnostic, "run_command", faux_run)
    return jouees


def _correctif() -> Fix:
    return _fix(["galaxy", "principal"], repli=[["galaxy", "repli"]])


def test_le_repli_part_quand_galaxy_echoue(monkeypatch: pytest.MonkeyPatch) -> None:
    jouees = _commandes_jouees(monkeypatch, {"principal": 1, "repli": 0})
    assert diagnostic._executer_correctif(_correctif()) == 0
    assert jouees == ["principal", "repli"]


def test_le_repli_ne_part_pas_quand_galaxy_repond(monkeypatch: pytest.MonkeyPatch) -> None:
    jouees = _commandes_jouees(monkeypatch, {"principal": 0, "repli": 0})
    assert diagnostic._executer_correctif(_correctif()) == 0
    assert jouees == ["principal"]


def test_un_repli_en_echec_rend_son_code(monkeypatch: pytest.MonkeyPatch) -> None:
    jouees = _commandes_jouees(monkeypatch, {"principal": 1, "repli": 4})
    assert diagnostic._executer_correctif(_correctif()) == 4
    assert jouees == ["principal", "repli"]


def test_un_correctif_sans_repli_s_arrete_au_premier_echec(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    jouees = _commandes_jouees(monkeypatch, {"principal": 3, "repli": 0})
    assert diagnostic._executer_correctif(_fix(["galaxy", "principal"])) == 3
    assert jouees == ["principal"]


# ── Le catalogue du test de livraison déclare son repli ────────────────────


def test_le_catalogue_de_livraison_declare_un_repli_git() -> None:
    """Le test de livraison exerce le repli, et passe même Galaxy en panne."""
    racine = Path(__file__).resolve().parents[1] / "tests_livraison" / "catalogue"
    principal = (racine / "requirements.yml").read_text(encoding="utf-8")
    repli = (racine / "requirements.git.yml").read_text(encoding="utf-8")
    assert "ansible.posix" in principal
    assert "type: git" in repli
    assert "ansible.posix.git" in repli
