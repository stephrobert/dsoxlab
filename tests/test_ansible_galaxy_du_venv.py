"""`ansible-galaxy` se cherche aussi à côté de l'interpréteur de dsoxlab.

`uv tool install dsoxlab` n'expose que le binaire `dsoxlab` dans le PATH, alors
qu'`ansible-core`, dépendance déclarée, pose `ansible-galaxy` dans le venv de
l'outil. La 0.11.4 trouvait déjà `ansible-playbook` à cet endroit, pas
`ansible-galaxy`. Mesuré le 2026-12-02 sur une Ubuntu 24.04 sans autre Ansible :
`doctor` marquait les collections du catalogue « non mesurées », la commande
qu'il proposait n'existait pas dans le PATH, et `--fix` n'aurait pas pu
l'exécuter.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import pytest

from dsoxlab.infra import ansible as ansible_infra
from dsoxlab.services import collections_ansible
from dsoxlab.services.doctor_controles import remedes


def _venv_avec_galaxy(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, *, present: bool) -> Path:
    """Un faux venv : `sys.executable` dans un `bin/`, avec ou sans ansible-galaxy."""
    bin_dir = tmp_path / "venv" / "bin"
    bin_dir.mkdir(parents=True)
    (bin_dir / "python").write_text("", encoding="utf-8")
    monkeypatch.setattr(ansible_infra.sys, "executable", str(bin_dir / "python"))
    binaire = bin_dir / "ansible-galaxy"
    if present:
        binaire.write_text("#!/bin/sh\n", encoding="utf-8")
        binaire.chmod(0o755)
    return binaire


def test_le_venv_de_dsoxlab_suffit(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    binaire = _venv_avec_galaxy(monkeypatch, tmp_path, present=True)
    monkeypatch.setattr(ansible_infra.shutil, "which", lambda nom: None)
    assert ansible_infra.commande_ansible_galaxy() == str(binaire)


def test_le_path_garde_le_nom_nu(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Trouvé dans le PATH, la commande affichée reste celle qu'on tape."""
    _venv_avec_galaxy(monkeypatch, tmp_path, present=True)
    monkeypatch.setattr(ansible_infra.shutil, "which", lambda nom: f"/usr/bin/{nom}")
    assert ansible_infra.commande_ansible_galaxy() == "ansible-galaxy"


def test_introuvable_garde_le_nom_nu(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    _venv_avec_galaxy(monkeypatch, tmp_path, present=False)
    monkeypatch.setattr(ansible_infra.shutil, "which", lambda nom: None)
    assert ansible_infra.commande_ansible_galaxy() == "ansible-galaxy"


def test_le_geste_et_le_remede_nomment_le_binaire_du_venv(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
) -> None:
    """La commande lancée par `--fix` et celle affichée doivent marcher recopiées."""
    binaire = _venv_avec_galaxy(monkeypatch, tmp_path, present=True)
    monkeypatch.setattr(ansible_infra.shutil, "which", lambda nom: None)
    besoins = collections_ansible.BesoinsEnCollections(
        exigees={"community.general": "labs/x/setup.yaml"},
        installees=frozenset(),
        declaration=tmp_path / "requirements.yml",
    )
    geste = collections_ansible.geste_d_installation(besoins)
    assert geste is not None
    assert geste[0] == str(binaire)

    sys_ = remedes.Systeme(remedes.Famille.DEBIAN, "ubuntu", "Ubuntu 24.04")
    remede = remedes.remede("collections", sys_, fichier="requirements.yml")
    assert remede is not None
    assert remede.lignes[0].startswith(f"{binaire} collection install -r ")


_PATH_SANS_ANSIBLE = "/usr/bin:/bin"


@pytest.mark.skipif(
    not (Path(sys.executable).parent / "ansible-galaxy").is_file()
    or shutil.which("ansible-galaxy", path=_PATH_SANS_ANSIBLE) is not None,
    reason="il faut ansible-core dans le venv des tests, et aucun ansible-galaxy système",
)
def test_les_collections_se_mesurent_avec_le_seul_ansible_du_venv(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Le vrai `ansible-galaxy collection list`, avec un PATH sans Ansible."""
    monkeypatch.setenv("PATH", _PATH_SANS_ANSIBLE)
    assert collections_ansible.collections_installees() is not None
