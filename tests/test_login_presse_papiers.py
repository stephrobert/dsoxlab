"""`login` : Entrée sur une ligne vide colle le presse-papiers.

Vécu en 0.13.0 dans l'espace de formation : le collage au clavier n'arrivait pas
dans le panneau de connexion, et l'invite redemandait sans fin sur chaque Entrée.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from typer.testing import CliRunner

from dsoxlab.cli import app, compte
from dsoxlab.i18n import _
from dsoxlab.services import sync_service
from dsoxlab.sync import ErreurPortail
from dsoxlab.utils import presse_papiers
from dsoxlab.utils.shell import CommandResult

runner = CliRunner()


def _login(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, saisie: str, lu: str | None,
           *, lisible: bool = True) -> tuple[list[str], str]:
    recu: list[str] = []
    monkeypatch.setattr(compte, "_root", lambda lab_home: tmp_path)
    monkeypatch.setattr(compte, "_portail",
                        lambda root: SimpleNamespace(identite=SimpleNamespace(url_retour="https://portail/retour")))
    monkeypatch.setattr(presse_papiers, "commande_de_lecture", lambda: ["lecteur"] if lisible else None)
    monkeypatch.setattr(presse_papiers, "lire", lambda: lu)

    def connecter(identite: Any, *, sans_navigateur: bool, demander: Any) -> None:
        recu.append(demander("https://portail/authorize"))
        raise ErreurPortail(0, "arret_du_test")

    monkeypatch.setattr(sync_service, "connecter", connecter)
    resultat = runner.invoke(app, ["login"], input=saisie)
    return recu, resultat.output


def test_entree_seule_colle_le_presse_papiers(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    recu, sortie = _login(monkeypatch, tmp_path, "\n", "https://portail/retour?code=abc&state=x")
    assert recu == ["https://portail/retour?code=abc&state=x"]
    assert _("login_entree_colle") in sortie


def test_ce_qui_est_tape_l_emporte_sur_le_presse_papiers(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    recu, _sortie = _login(monkeypatch, tmp_path, "code-tape\n", "autre-chose")
    assert recu == ["code-tape"]


def test_un_presse_papiers_vide_le_dit_puis_redemande(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    recu, sortie = _login(monkeypatch, tmp_path, "\ncode-tape\n", None)
    assert recu == ["code-tape"]
    assert _("login_presse_papiers_vide").split(":")[0] in sortie


def test_sans_outil_de_lecture_l_invite_ne_promet_rien(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    recu, sortie = _login(monkeypatch, tmp_path, "\ncode-tape\n", None, lisible=False)
    assert recu == ["code-tape"]
    assert _("login_entree_colle") not in sortie


def _sans_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for cle in ("SSH_CONNECTION", "SSH_CLIENT", "SSH_TTY", "WSL_DISTRO_NAME", "WAYLAND_DISPLAY", "DISPLAY"):
        monkeypatch.delenv(cle, raising=False)
    monkeypatch.setattr(presse_papiers.shutil, "which", lambda nom: f"/usr/bin/{nom}")


def test_wayland_puis_x11_choisissent_leur_outil(monkeypatch: pytest.MonkeyPatch) -> None:
    _sans_env(monkeypatch)
    monkeypatch.setenv("DISPLAY", ":0")
    assert presse_papiers.commande_de_lecture() == ["xclip", "-selection", "clipboard", "-o"]
    monkeypatch.setenv("WAYLAND_DISPLAY", "wayland-0")
    assert presse_papiers.commande_de_lecture() == ["wl-paste", "--no-newline"]


def test_en_ssh_rien_n_est_lu(monkeypatch: pytest.MonkeyPatch) -> None:
    _sans_env(monkeypatch)
    monkeypatch.setenv("WAYLAND_DISPLAY", "wayland-0")
    monkeypatch.setenv("SSH_CONNECTION", "1.2.3.4 5 6.7.8.9 22")
    assert presse_papiers.commande_de_lecture() is None


def test_lire_refuse_le_vide_l_echec_et_le_trop_long(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(presse_papiers, "commande_de_lecture", lambda: ["lecteur"])

    def sortie(texte: str, code: int = 0) -> None:
        monkeypatch.setattr(presse_papiers, "run_command",
                            lambda *a, **k: CommandResult(returncode=code, stdout=texte, stderr=""))

    sortie("  le-code \n")
    assert presse_papiers.lire() == "le-code"
    sortie("   ")
    assert presse_papiers.lire() is None
    sortie("le-code", code=1)
    assert presse_papiers.lire() is None
    sortie("x" * (presse_papiers.TAILLE_MAX + 1))
    assert presse_papiers.lire() is None
