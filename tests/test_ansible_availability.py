"""`ansible-runner` importable ne veut pas dire qu'un playbook peut tourner.

Mesuré sur une machine neuve : `uv tool install dsoxlab` posait un outil de
18 Mo dont le `bin/` ne contenait ni `ansible` ni `ansible-playbook`. Le
commentaire du `pyproject.toml` affirmait pourtant qu'ansible-core arrivait en
transitif.

Le coût de cet écart : `is_available()` répondait vrai, `dsoxlab doctor`
affichait « ansible-runner: OK », et tout `dsoxlab run` sur un lab `vm` sortait
en `rc=127`, code shell de « commande introuvable » que rien ne traduisait.

Ce module épingle les deux moitiés du contrôle, et le message qui les
distingue : la bibliothèque absente et l'exécutable absent ne se réparent pas
de la même façon.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import pytest

from dsoxlab.infra import ansible as ansible_infra


def _interpreteur_isole(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, *, avec_playbook: bool) -> Path:
    """Un faux venv : `sys.executable` dans un `bin/`, avec ou sans ansible-playbook."""
    bin_dir = tmp_path / "venv" / "bin"
    bin_dir.mkdir(parents=True)
    (bin_dir / "python").write_text("", encoding="utf-8")
    monkeypatch.setattr(ansible_infra.sys, "executable", str(bin_dir / "python"))
    binaire = bin_dir / "ansible-playbook"
    if avec_playbook:
        binaire.write_text("#!/bin/sh\n", encoding="utf-8")
        binaire.chmod(0o755)
    return binaire


def test_sans_ansible_playbook_rien_n_est_disponible(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
) -> None:
    """Le faux positif qui coûtait un rc=127 inexplicable."""
    monkeypatch.setattr(ansible_infra.shutil, "which", lambda name: None)
    _interpreteur_isole(monkeypatch, tmp_path, avec_playbook=False)
    assert ansible_infra.has_ansible_playbook() is False
    assert ansible_infra.is_available() is False


def test_l_ansible_playbook_du_venv_de_dsoxlab_suffit(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
) -> None:
    """`uv tool install dsoxlab` installe ansible-core dans le venv de l'outil,
    mais n'expose pas `ansible-playbook` dans `~/.local/bin`. Mesuré le
    2026-12-01 dans une VM Ubuntu 24.04 : tout lab shell avec un `setup.yaml`
    échouait au `run`, alors que le binaire était là, à côté de l'interpréteur.
    """
    monkeypatch.setattr(ansible_infra.shutil, "which", lambda name: None)
    binaire = _interpreteur_isole(monkeypatch, tmp_path, avec_playbook=True)
    assert ansible_infra.chemin_ansible_playbook() == str(binaire)
    assert ansible_infra.has_ansible_playbook() is True


def test_le_path_reste_prioritaire_sur_le_venv(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
) -> None:
    """Un Ansible installé par l'utilisateur garde la main : il porte peut-être
    les bibliothèques Python que ses filtres et lookups demandent."""
    monkeypatch.setattr(
        ansible_infra.shutil, "which",
        lambda name: "/opt/perso/ansible-playbook" if name == "ansible-playbook" else None,
    )
    _interpreteur_isole(monkeypatch, tmp_path, avec_playbook=True)
    assert ansible_infra.chemin_ansible_playbook() == "/opt/perso/ansible-playbook"


_PATH_SANS_ANSIBLE = "/usr/bin:/bin"


@pytest.mark.skipif(
    not (Path(sys.executable).parent / "ansible-playbook").is_file()
    or shutil.which("ansible-playbook", path=_PATH_SANS_ANSIBLE) is not None,
    reason="il faut ansible-core dans le venv des tests, et aucun ansible-playbook système",
)
def test_un_vrai_playbook_tourne_avec_le_seul_ansible_du_venv(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
) -> None:
    """Trouver le binaire ne suffit pas : ansible-runner lance `ansible-playbook`
    par son nom, donc il faut aussi qu'il le trouve. Un faux `ansible_runner.run`
    ne l'aurait pas vu : le premier correctif passait `binary=`, qu'un test
    simulé acceptait, et qui met ansible-runner en mode brut, sans le playbook
    dans la commande."""
    monkeypatch.setenv("PATH", _PATH_SANS_ANSIBLE)
    playbook = tmp_path / "setup.yaml"
    playbook.write_text(
        "- hosts: localhost\n  gather_facts: false\n  tasks:\n"
        "    - ansible.builtin.debug:\n        msg: venv\n",
        encoding="utf-8",
    )
    inventaire = {"all": {"hosts": {"localhost": {
        "ansible_connection": "local", "ansible_python_interpreter": sys.executable,
    }}}}

    resultat = ansible_infra.run_playbook(playbook_path=playbook, inventory=inventaire)

    assert resultat.ok, resultat.stdout[-2000:]


def test_le_message_ne_parle_plus_de_lab_vm() -> None:
    """Un lab shell avec un `setup.yaml` joue aussi un playbook : le message
    « un lab vm » envoyait chercher l'erreur au mauvais endroit."""
    from dsoxlab.i18n.strings import en, fr

    assert " vm " not in en.STRINGS["err_ansible_playbook_missing"]
    assert " vm " not in fr.STRINGS["err_ansible_playbook_missing"]


def test_avec_ansible_playbook_tout_est_disponible(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        ansible_infra.shutil, "which",
        lambda name: "/usr/bin/ansible-playbook" if name == "ansible-playbook" else None,
    )
    assert ansible_infra.has_ansible_playbook() is True
    assert ansible_infra.is_available() is True


def test_le_message_nomme_l_executable_manquant(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Un message qui parle d'ansible-runner enverrait réinstaller ce qui est
    déjà là. Il doit nommer ansible-core, qui est ce qui manque."""
    monkeypatch.setattr(ansible_infra, "chemin_ansible_playbook", lambda: None)
    playbook = tmp_path / "setup.yaml"
    playbook.write_text("- hosts: all\n", encoding="utf-8")

    with pytest.raises(ansible_infra.AnsibleNotInstalled) as leve:
        ansible_infra.run_playbook(playbook_path=playbook, inventory={})

    message = str(leve.value)
    assert "ansible-playbook" in message
    assert "ansible-core" in message


def test_l_exception_est_une_runtime_error() -> None:
    """La CLI attrape `RuntimeError` pour rendre une phrase plutôt qu'une
    traceback : si cette filiation disparaît, le message redevient un plantage.
    """
    assert issubclass(ansible_infra.AnsibleNotInstalled, RuntimeError)


def test_ansible_core_est_declare_en_dependance() -> None:
    """Le correctif de fond : ansible-runner ne le tire pas.

    Ce test lit `pyproject.toml` plutôt que l'environnement : ce qui compte est
    ce qui sera installé chez l'utilisateur, pas ce que porte cette machine-ci.
    """
    import tomllib

    racine = Path(__file__).resolve().parent.parent
    data = tomllib.loads((racine / "pyproject.toml").read_text(encoding="utf-8"))
    deps = data["project"]["dependencies"]

    assert any(d.startswith("ansible-core") for d in deps), (
        "ansible-core doit être déclaré explicitement : ansible-runner ne "
        "l'installe pas, et sans lui tout lab vm sort en rc=127"
    )
