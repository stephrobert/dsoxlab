"""Terraform sur un poste neuf : la détection et la commande d'installation.

Deux défauts mesurés le 2026-12-23 sur une Debian 13 minimale (issues #521 et
#522) :

- ``is_available()`` rendait toujours vrai. ``run_command(check=False)`` ne
  lève plus quand le binaire manque (0.1.77), il rend un résultat en échec.
  ``instructor bootstrap`` affichait donc « terraform : OK » sans Terraform, et
  ``provision`` tombait plus loin sur une ``FileNotFoundError`` brute.
- La commande de ``doctor`` pour Debian appelait ``wget``, ``gpg`` et
  ``lsb_release``, absents d'une Debian minimale. La ligne du dépôt s'écrivait
  sans nom de version, et ``apt update`` refusait ensuite tout.

Les tests jouent le comportement : un PATH sans terraform, et la ligne du dépôt
évaluée par un vrai bash, sans ``lsb_release``, sur un ``os-release`` Debian.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

from dsoxlab.infra import terraform
from dsoxlab.services.doctor_controles import remedes

_DEBIAN_13 = (
    'PRETTY_NAME="Debian GNU/Linux 13 (trixie)"\n'
    'NAME="Debian GNU/Linux"\nVERSION_ID="13"\nVERSION="13 (trixie)"\n'
    "VERSION_CODENAME=trixie\nID=debian\n"
)
_UBUNTU_24 = (
    'PRETTY_NAME="Ubuntu 24.04 LTS"\nNAME="Ubuntu"\nVERSION_ID="24.04"\n'
    "VERSION_CODENAME=noble\nID=ubuntu\nID_LIKE=debian\nUBUNTU_CODENAME=noble\n"
)
_LINUX_MINT = (
    'PRETTY_NAME="Linux Mint 22"\nNAME="Linux Mint"\nVERSION_CODENAME=wilma\n'
    "ID=linuxmint\nID_LIKE=\"ubuntu debian\"\nUBUNTU_CODENAME=noble\n"
)


def test_terraform_absent_du_path_n_est_pas_disponible(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
) -> None:
    """Sans binaire terraform, la détection répond non (#522)."""
    monkeypatch.setenv("PATH", str(tmp_path))
    assert terraform.is_available() is False


def test_terraform_present_dans_le_path_est_disponible(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
) -> None:
    """Un terraform qui répond à ``version`` est détecté."""
    faux = tmp_path / "terraform"
    faux.write_text("#!/bin/sh\necho 'Terraform v1.17.3'\n")
    faux.chmod(0o755)
    monkeypatch.setenv("PATH", str(tmp_path))
    assert terraform.is_available() is True


def test_un_terraform_qui_echoue_n_est_pas_disponible(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
) -> None:
    """Un terraform présent mais cassé (code non nul) ne compte pas."""
    faux = tmp_path / "terraform"
    faux.write_text("#!/bin/sh\nexit 1\n")
    faux.chmod(0o755)
    monkeypatch.setenv("PATH", str(tmp_path))
    assert terraform.is_available() is False


def _remede_debian(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, contenu: str,
) -> remedes.Remede:
    chemin = tmp_path / "os-release"
    chemin.write_text(contenu)
    monkeypatch.setattr(remedes, "OS_RELEASE", chemin)
    r = remedes.remede("terraform", remedes.systeme())
    assert r is not None
    return r


def _ligne_du_depot(r: remedes.Remede) -> str:
    lignes = [ligne for ligne in r.lignes if "sources.list.d/hashicorp.list" in ligne]
    assert len(lignes) == 1, r.lignes
    return lignes[0]


@pytest.mark.parametrize(("contenu", "attendu"), [
    (_DEBIAN_13, "trixie"),
    (_UBUNTU_24, "noble"),
    (_LINUX_MINT, "noble"),
])
def test_la_ligne_du_depot_nomme_la_version_sans_lsb_release(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, contenu: str, attendu: str,
) -> None:
    """Jouée par bash sans lsb_release, la ligne écrit un dépôt valide (#521).

    Le fichier ``os-release`` lu par la commande est remplacé par celui du
    test, et ``sudo tee`` par une écriture locale : c'est la commande elle-même
    qui tourne, pas une copie de sa logique.
    """
    bash = shutil.which("bash")
    assert bash is not None
    r = _remede_debian(monkeypatch, tmp_path, contenu)
    os_release = tmp_path / "os-release"
    sortie = tmp_path / "hashicorp.list"
    commande = (
        _ligne_du_depot(r)
        .replace("/etc/os-release", str(os_release))
        .replace("sudo tee /etc/apt/sources.list.d/hashicorp.list", f"tee {sortie}")
    )
    bin_min = tmp_path / "bin"
    bin_min.mkdir()
    for outil in ("dpkg", "tee", "grep", "echo"):
        vrai = shutil.which(outil)
        if outil == "dpkg":
            faux = bin_min / "dpkg"
            faux.write_text("#!/bin/sh\necho amd64\n")
            faux.chmod(0o755)
        elif vrai is not None:
            (bin_min / outil).symlink_to(vrai)
    resultat = subprocess.run(
        [bash, "--noprofile", "--norc", "-c", commande],
        env={"PATH": str(bin_min)}, capture_output=True, text=True, check=False,
    )
    assert resultat.returncode == 0, resultat.stderr
    assert "lsb_release" not in resultat.stderr
    ligne = sortie.read_text().strip()
    assert ligne.endswith(f"https://apt.releases.hashicorp.com {attendu} main"), ligne


def test_la_commande_debian_installe_ses_propres_outils(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
) -> None:
    """Chaque outil appelé hors apt est installé par une ligne précédente (#521).

    Une Debian minimale n'a ni wget, ni gpg, ni lsb_release. curl et gpg
    servent à poser la clé : la commande doit les installer avant de s'en
    servir, et ne jamais appeler wget ni lsb_release.
    """
    r = _remede_debian(monkeypatch, tmp_path, _DEBIAN_13)
    texte = "\n".join(r.lignes)
    assert "wget" not in texte
    assert "lsb_release" not in texte
    installe = next(
        (i for i, ligne in enumerate(r.lignes) if "apt install" in ligne and "gpg" in ligne),
        None,
    )
    assert installe is not None, r.lignes
    for outil in ("curl", "gpg"):
        assert outil in r.lignes[installe], r.lignes
        premier_usage = next(
            i for i, ligne in enumerate(r.lignes)
            if outil in ligne and "apt install" not in ligne
        )
        assert premier_usage > installe, (outil, r.lignes)


@pytest.mark.skipif(
    os.environ.get("DSOXLAB_E2E_DOCKER") != "1",
    reason="banc réel dans un conteneur debian:13, joué à la demande",
)
def test_la_commande_debian_dans_un_conteneur_neuf(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
) -> None:
    """Le banc réel : les lignes jouées dans debian:13 posent terraform."""
    r = _remede_debian(monkeypatch, tmp_path, _DEBIAN_13)
    script = "set -e\n" + "\n".join(
        ligne.replace("sudo ", "").replace("apt install", "apt-get install -y")
        .replace("apt update", "apt-get update")
        for ligne in r.lignes
    ) + "\nterraform version\n"
    resultat = subprocess.run(
        ["docker", "run", "--rm", "-i", "debian:13", "bash", "-s"],
        input=script, capture_output=True, text=True, check=False, timeout=600,
    )
    assert resultat.returncode == 0, resultat.stdout[-2000:] + resultat.stderr[-2000:]
    assert "Terraform v" in resultat.stdout
