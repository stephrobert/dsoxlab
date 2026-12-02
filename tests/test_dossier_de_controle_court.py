"""Un HOME long ne doit pas rendre toutes les machines injoignables.

Ansible place ses sockets SSH dans `~/.ansible/cp`. Au-delà d'environ 70
caractères de HOME, le chemin dépasse les 107 octets d'un socket Unix, ssh
refuse, et chaque machine sort en UNREACHABLE : ça se lit comme une panne
réseau. Trouvé par le test de livraison le 2026-12-02 (HOME de 90 caractères).
"""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

import pytest

from dsoxlab.infra import ansible


def _home(monkeypatch: pytest.MonkeyPatch, home: Path) -> None:
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: home))
    monkeypatch.delenv("ANSIBLE_SSH_CONTROL_PATH_DIR", raising=False)
    monkeypatch.delenv("ANSIBLE_SSH_CONTROL_PATH", raising=False)


def test_un_home_court_garde_le_defaut_d_ansible(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _home(monkeypatch, Path("/home/bob"))
    assert ansible._dossier_de_controle_court() is None


def test_un_home_long_recoit_un_dossier_court_et_prive(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _home(monkeypatch, Path("/home/bob") / ("x" * 80))
    # Pas `tmp_path` : son chemin dépasse à lui seul la limite à mesurer.
    runtime = Path(tempfile.mkdtemp(prefix="cp"))
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(runtime))
    if len(str(runtime)) + ansible._SUFFIXE_SOCKET + len("/dsoxlab-cp") > ansible._SOCKET_MAX:
        pytest.skip("répertoire temporaire du banc trop long pour ce test")

    dossier = ansible._dossier_de_controle_court()

    assert dossier == str(runtime / "dsoxlab-cp")
    assert len(dossier) + ansible._SUFFIXE_SOCKET <= ansible._SOCKET_MAX
    assert not Path(dossier).stat().st_mode & 0o077
    assert ansible._env_overrides()["ANSIBLE_SSH_CONTROL_PATH_DIR"] == dossier
    shutil.rmtree(runtime)


def test_le_choix_de_l_utilisateur_est_respecte(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _home(monkeypatch, Path("/home/bob") / ("x" * 80))
    monkeypatch.setenv("ANSIBLE_SSH_CONTROL_PATH_DIR", "/ailleurs")
    assert ansible._dossier_de_controle_court() is None
    assert ansible._env_overrides()["ANSIBLE_SSH_CONTROL_PATH_DIR"] == "/ailleurs"


def test_un_dossier_d_un_autre_compte_est_refuse(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
) -> None:
    """Un dossier ouvert à tous ne reçoit pas nos sockets."""
    _home(monkeypatch, Path("/home/bob") / ("x" * 80))
    runtime = tmp_path / "r"
    (runtime / "dsoxlab-cp").mkdir(parents=True)
    (runtime / "dsoxlab-cp").chmod(0o777)
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(runtime))
    monkeypatch.setattr(ansible.tempfile, "gettempdir", lambda: "/nulle-part-inexistant")

    assert ansible._dossier_de_controle_court() is None
