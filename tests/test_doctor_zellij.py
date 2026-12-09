"""`doctor` contrôle Zellij et `doctor --fix --clients` l'installe.

Zellij ne sert qu'à `--immersive` : il reste informatif, il n'entre jamais dans
le requis, et seul le profil `clients` (ou `all`) le fait entrer au plan.
Le téléchargement est simulé : un test qui frappe GitHub mesurerait le réseau.
"""

from __future__ import annotations

import hashlib
import io
import subprocess
import tarfile
from pathlib import Path
from types import SimpleNamespace

import pytest

from dsoxlab.services import zellij_install
from dsoxlab.services.doctor_controles import outillage
from dsoxlab.services.doctor_controles.modele import DoctorReport
from dsoxlab.services.doctor_controles.remedes import TABLE, VERSION_ZELLIJ, remede, systeme
from dsoxlab.services.remediation import planifier

BINAIRE = b"#!/bin/sh\necho zellij-factice\n"


def _archive(nom: str = "target/x86_64-unknown-linux-musl/release/zellij",
             contenu: bytes = BINAIRE) -> bytes:
    tampon = io.BytesIO()
    with tarfile.open(fileobj=tampon, mode="w:gz") as tar:
        info = tarfile.TarInfo(nom)
        info.size = len(contenu)
        info.mode = 0o755
        tar.addfile(info, io.BytesIO(contenu))
    return tampon.getvalue()


def _simuler_reseau(monkeypatch: pytest.MonkeyPatch, archive: bytes, somme: str) -> list[str]:
    """Remplace le téléchargement : rend l'archive et son fichier de somme, et note les URL."""
    demandees: list[str] = []

    def telecharger(adresse: str) -> bytes:
        demandees.append(adresse)
        if adresse.endswith(".tar.gz"):
            return archive
        return f"{somme}  target/x86_64-unknown-linux-musl/release/zellij\n".encode()

    monkeypatch.setattr(zellij_install, "_telecharger", telecharger)
    monkeypatch.setattr(zellij_install.platform, "machine", lambda: "x86_64")
    return demandees


def test_la_somme_juste_installe_un_binaire_executable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    demandees = _simuler_reseau(monkeypatch, _archive(), hashlib.sha256(BINAIRE).hexdigest())

    message = zellij_install.installer(dossier=tmp_path / "bin")

    assert message is None
    cible = tmp_path / "bin" / "zellij"
    assert cible.read_bytes() == BINAIRE
    assert cible.stat().st_mode & 0o111
    assert all(f"/v{VERSION_ZELLIJ}/" in adresse for adresse in demandees)
    assert not list((tmp_path / "bin").glob(".zellij*"))


def test_une_somme_differente_ne_pose_rien(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    _simuler_reseau(monkeypatch, _archive(), "0" * 64)

    message = zellij_install.installer(dossier=tmp_path / "bin")

    assert message is not None
    assert "SHA256" in message or "sha256" in message.lower()
    assert not (tmp_path / "bin").exists()


def test_la_somme_est_celle_du_binaire_pas_celle_de_l_archive(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Le `.sha256sum` d'une release porte sur le binaire extrait (mesuré sur la 0.45.1)."""
    archive = _archive()
    _simuler_reseau(monkeypatch, archive, hashlib.sha256(archive).hexdigest())

    assert zellij_install.installer(dossier=tmp_path / "bin") is not None
    assert not (tmp_path / "bin" / "zellij").exists()


def test_une_archive_sans_binaire_est_refusee(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    _simuler_reseau(monkeypatch, _archive(nom="LICENSE"), hashlib.sha256(BINAIRE).hexdigest())

    assert zellij_install.installer(dossier=tmp_path / "bin") is not None
    assert not (tmp_path / "bin").exists()


def test_une_architecture_sans_release_est_dite(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(zellij_install.platform, "machine", lambda: "riscv64")

    message = zellij_install.installer(dossier=tmp_path / "bin")

    assert message is not None
    assert "riscv64" in message


def test_une_panne_reseau_rend_un_message_sans_trace(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    def coupe(adresse: str) -> bytes:
        raise OSError("réseau coupé")

    monkeypatch.setattr(zellij_install, "_telecharger", coupe)
    monkeypatch.setattr(zellij_install.platform, "machine", lambda: "x86_64")

    message = zellij_install.installer(dossier=tmp_path / "bin")

    assert message is not None
    assert "réseau coupé" in message


def test_zellij_absent_donne_un_controle_avec_remede(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(outillage.shutil, "which", lambda nom: None)
    monkeypatch.setattr(zellij_install, "dossier_d_installation", lambda: Path("/nulle/part"))

    controle = outillage._check_zellij()

    assert not controle.ok
    assert controle.remede is not None
    assert controle.remede.cle == "zellij"
    assert controle.remede.root is False


def test_zellij_present_est_vert_avec_sa_version(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(outillage.shutil, "which", lambda nom: f"/usr/bin/{nom}")
    monkeypatch.setattr(
        outillage._doctor(), "_sonder",
        lambda commande, **_: SimpleNamespace(returncode=0, stdout="zellij 0.45.1\n", stderr=""),
    )

    controle = outillage._check_zellij()

    assert controle.ok
    assert "0.45.1" in controle.detail


def test_installe_mais_hors_du_path_se_dit_au_lieu_de_absent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    (tmp_path / "zellij").write_text("x", encoding="utf-8")
    monkeypatch.setattr(outillage.shutil, "which", lambda nom: None)
    monkeypatch.setattr(zellij_install, "dossier_d_installation", lambda: tmp_path)

    controle = outillage._check_zellij()

    assert not controle.ok
    assert "PATH" in controle.detail
    assert controle.remede is None


def _rapport_avec_zellij_absent(monkeypatch: pytest.MonkeyPatch) -> DoctorReport:
    monkeypatch.setattr(outillage.shutil, "which", lambda nom: None)
    monkeypatch.setattr(zellij_install, "dossier_d_installation", lambda: Path("/nulle/part"))
    return DoctorReport(optional=[outillage._check_zellij()])


def test_le_profil_socle_n_installe_pas_zellij(monkeypatch: pytest.MonkeyPatch) -> None:
    plan = planifier(_rapport_avec_zellij_absent(monkeypatch), profil="socle",
                     actions={"zellij": lambda: None})

    assert plan.executables == 0


def test_le_profil_clients_installe_zellij_sans_sudo(monkeypatch: pytest.MonkeyPatch) -> None:
    plan = planifier(_rapport_avec_zellij_absent(monkeypatch), profil="clients",
                     actions={"zellij": lambda: None})

    assert [e.cle for e in plan.sans_sudo] == ["zellij"]
    assert plan.root == []
    assert plan.manuelles == []


def test_la_ligne_affichee_est_du_shell_valide() -> None:
    ligne = remede("zellij", systeme())
    assert ligne is not None
    assert "zellij" in TABLE
    for texte in ligne.lignes:
        resultat = subprocess.run(["bash", "--noprofile", "--norc", "-n", "-c", texte],
                                  capture_output=True, text=True, check=False)
        assert resultat.returncode == 0, resultat.stderr
