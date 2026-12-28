"""Aucune collection ne s'installe depuis Galaxy.

Décision du mainteneur, le 2026-12-28 : galaxy.ansible.com a été compromis
(attaque datée du 2026-12-07), et une collection s'exécute sur le contrôleur
avec tous les droits du compte. dsoxlab ne propose donc plus jamais
d'installation par nom de collection, ce qui part sur Galaxy.

Le seul geste proposé joue un fichier de dépendances dont chaque entrée est une
source Git (`type: git`, un commit ou un tag exact), avec `--no-deps` : sans lui,
ansible-galaxy résout les dépendances d'une collection Git... sur Galaxy. Mesuré
pendant la panne du 2026-12-26. Les dépendances se déclarent donc à la main,
dans le même fichier.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from dsoxlab.cli import catalogues
from dsoxlab.services import collections_ansible, doctor
from dsoxlab.utils.shell import CommandResult

_POSIX_GIT = (
    "collections:\n"
    "  - name: https://github.com/ansible-collections/ansible.posix.git\n"
    "    type: git\n"
    "    version: e98d9a0756458be1ac710988498000973889075c\n"
)
_POSIX_GALAXY = "collections:\n  - name: ansible.posix\n    version: \"2.2.2\"\n"


def _ecrire(chemin: Path, contenu: str) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(contenu, encoding="utf-8")


def _rien_d_installe(monkeypatch: pytest.MonkeyPatch) -> None:
    def faux_run(cmd: list[str], **kwargs: object) -> CommandResult:
        return CommandResult(returncode=0, stdout=json.dumps({}), stderr="")

    monkeypatch.setattr(collections_ansible, "run_command", faux_run)


def _commandes(check: doctor.Check) -> list[tuple[str, ...]]:
    if check.fix is None:
        return []
    return list(check.fix.commands) + list(check.fix.repli)


def _aucune_commande_ne_part_sur_galaxy(commandes: list[tuple[str, ...]]) -> None:
    for commande in commandes:
        if "install" in commande:
            assert "-r" in commande, commande
            assert "--no-deps" in commande, commande


# ── Le geste proposé ───────────────────────────────────────────────────────


def test_un_requirements_en_git_se_joue_avec_no_deps(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _ecrire(tmp_path / "requirements.yml", _POSIX_GIT)
    _rien_d_installe(monkeypatch)

    check = doctor._check_collections(tmp_path)

    assert not check.ok
    assert _commandes(check) == [(
        "ansible-galaxy", "collection", "install",
        "-r", str(tmp_path / "requirements.yml"), "--no-deps",
    )]


def test_un_requirements_a_noms_galaxy_n_est_jamais_joue(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Le rouge reste, mais sans geste : il n'y a rien de sûr à proposer."""
    _ecrire(tmp_path / "requirements.yml", _POSIX_GALAXY)
    _rien_d_installe(monkeypatch)

    check = doctor._check_collections(tmp_path)

    assert not check.ok
    assert check.fix is None


def test_une_seule_entree_galaxy_suffit_a_refuser_le_fichier(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Jouer le fichier installerait l'entrée Galaxy avec les autres."""
    _ecrire(
        tmp_path / "requirements.yml",
        _POSIX_GIT + "  - name: community.general\n    version: \"11.4.7\"\n",
    )
    _rien_d_installe(monkeypatch)

    assert doctor._check_collections(tmp_path).fix is None


def test_l_ancien_fichier_git_du_catalogue_prend_le_relais(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Un catalogue pas encore converti, mais qui porte `requirements.git.yml`."""
    _ecrire(tmp_path / "requirements.yml", _POSIX_GALAXY)
    _ecrire(tmp_path / "requirements.git.yml", _POSIX_GIT)
    _rien_d_installe(monkeypatch)

    check = doctor._check_collections(tmp_path)

    assert _commandes(check) == [(
        "ansible-galaxy", "collection", "install",
        "-r", str(tmp_path / "requirements.git.yml"), "--no-deps",
    )]


def test_sans_declaration_aucun_nom_n_est_installe(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Avant, `ansible-galaxy collection install community.general` : Galaxy."""
    _ecrire(
        tmp_path / "labs/l1/setup.yaml",
        "- hosts: lab_target\n  tasks:\n    - name: x\n"
        "      community.general.modprobe:\n        name: br_netfilter\n",
    )
    _rien_d_installe(monkeypatch)

    check = doctor._check_collections(tmp_path)

    assert not check.ok
    assert check.fix is None


def test_ansible_absent_ne_fait_pas_proposer_galaxy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Le chemin « Ansible pas encore installé » proposait aussi les noms."""
    _ecrire(
        tmp_path / "labs/l1/setup.yaml",
        "- hosts: lab_target\n  tasks:\n    - name: x\n"
        "      community.general.modprobe:\n        name: br_netfilter\n",
    )

    def muet(cmd: list[str], **kwargs: object) -> CommandResult:
        return CommandResult(returncode=127, stdout="", stderr="")

    monkeypatch.setattr(collections_ansible, "run_command", muet)
    monkeypatch.setattr(doctor.ansible_infra, "has_ansible_playbook", lambda: False)

    check = doctor._check_collections(tmp_path)

    _aucune_commande_ne_part_sur_galaxy(_commandes(check))


def test_ansible_absent_garde_le_geste_git(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _ecrire(tmp_path / "requirements.yml", _POSIX_GIT)

    def muet(cmd: list[str], **kwargs: object) -> CommandResult:
        return CommandResult(returncode=127, stdout="", stderr="")

    monkeypatch.setattr(collections_ansible, "run_command", muet)
    monkeypatch.setattr(doctor.ansible_infra, "has_ansible_playbook", lambda: False)

    check = doctor._check_collections(tmp_path)

    assert _commandes(check) == [(
        "ansible-galaxy", "collection", "install",
        "-r", str(tmp_path / "requirements.yml"), "--no-deps",
    )]


# ── Ce que le catalogue déclare ────────────────────────────────────────────


def test_le_nom_d_une_source_git_se_lit_dans_son_url(tmp_path: Path) -> None:
    """Sinon une collection déclarée en Git ne serait plus comptée comme exigée."""
    _ecrire(
        tmp_path / "requirements.yml",
        _POSIX_GIT
        + "  - name: git+https://github.com/ansible-collections/community.general.git\n"
        "    version: cc761228a823927e5e9e85a6d8b0683aa0269ddd\n",
    )

    declarees = collections_ansible.collections_declarees(tmp_path)

    assert set(declarees) == {"ansible.posix", "community.general"}


def test_une_url_sans_nom_de_collection_ne_casse_rien(tmp_path: Path) -> None:
    """`containers/ansible-podman-collections` : le nom ne s'y lit pas, on l'ignore."""
    _ecrire(
        tmp_path / "requirements.yml",
        "collections:\n"
        "  - name: https://github.com/containers/ansible-podman-collections.git\n"
        "    type: git\n    version: \"1.19.2\"\n",
    )

    assert collections_ansible.collections_declarees(tmp_path) == {}


# ── catalog add ────────────────────────────────────────────────────────────


def test_catalog_add_ne_propose_pas_galaxy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _ecrire(tmp_path / "requirements.yml", _POSIX_GALAXY)
    _rien_d_installe(monkeypatch)
    dits: list[str] = []
    monkeypatch.setattr(catalogues, "info", dits.append)

    catalogues._dire_les_collections_a_installer(tmp_path)

    assert dits, "le manque doit se dire"
    assert not any("collection install" in ligne for ligne in dits)


def test_catalog_add_propose_le_fichier_git(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _ecrire(tmp_path / "requirements.yml", _POSIX_GIT)
    _rien_d_installe(monkeypatch)
    dits: list[str] = []
    monkeypatch.setattr(catalogues, "info", dits.append)

    catalogues._dire_les_collections_a_installer(tmp_path)

    assert any("--no-deps" in ligne for ligne in dits)


# ── Le catalogue du test de livraison ──────────────────────────────────────


def test_le_catalogue_de_livraison_ne_declare_que_du_git() -> None:
    racine = Path(__file__).resolve().parents[1] / "tests_livraison" / "catalogue"
    assert collections_ansible.fichier_git(racine) == racine / "requirements.yml"
    assert not (racine / "requirements.git.yml").exists()
