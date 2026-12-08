"""Le collecteur `content` (ADR-0015, point 11) : un fichier nommé part, et rien d'autre."""

from __future__ import annotations

import hashlib
import os
from pathlib import Path

import pytest

from dsoxlab.cli.protegee import _montrer
from dsoxlab.models.lab import LabYamlError, _lire_collecte
from dsoxlab.reporting.console import console
from dsoxlab.services import validation_protegee as vp


@pytest.fixture
def travail(tmp_path: Path) -> Path:
    racine = (tmp_path / "work").resolve()
    racine.mkdir()
    return racine


def test_le_contenu_du_fichier_nomme_part_avec_son_empreinte(travail: Path) -> None:
    (travail / "compose.yaml").write_bytes(b"services: {}\n")
    (travail / "secret.env").write_text("JETON=abc\n")

    obs = vp._collecter_contenu(travail, "compose.yaml")

    assert obs["content"] == "services: {}\n"
    assert obs["sha256"] == hashlib.sha256(b"services: {}\n").hexdigest()
    assert "JETON" not in str(obs)


@pytest.mark.parametrize(
    ("preparer", "erreur"),
    [
        (lambda r: None, "missing"),
        (lambda r: (r / "f").mkdir(), "unreadable"),
        (lambda r: os.mkfifo(r / "f"), "not_a_file"),
        (lambda r: (r / "f").write_bytes(b"x" * (vp.CONTENU_MAX + 1)), "too_large"),
        (lambda r: (r / "f").write_bytes(b"\xff\xfe"), "not_text"),
    ],
)
def test_ce_qui_ne_part_pas_dit_pourquoi(travail: Path, preparer, erreur: str) -> None:
    preparer(travail)

    obs = vp._collecter_contenu(travail, "f")

    assert "content" not in obs
    # Un répertoire s'ouvre en lecture : selon le noyau, il sort en `not_a_file`.
    assert obs["error"] in ({erreur, "not_a_file"} if erreur == "unreadable" else {erreur})


@pytest.mark.parametrize("chemin", ["lien", "dossier/hors.txt"])
def test_un_lien_symbolique_ne_sort_jamais_du_repertoire(travail: Path, chemin: str) -> None:
    dehors = travail.parent / "dehors"
    dehors.mkdir()
    (dehors / "hors.txt").write_text("cle privee")
    (travail / "lien").symlink_to(dehors / "hors.txt")
    (travail / "dossier").symlink_to(dehors)

    obs = vp._collecter_contenu(travail, chemin)

    assert obs["error"] == "symlink"
    assert "cle privee" not in str(obs)


@pytest.mark.parametrize("chemin", ["", "/etc/passwd", "../solution.yaml", "a/../../b"])
def test_le_contrat_refuse_un_chemin_hors_du_repertoire(chemin: str) -> None:
    with pytest.raises(LabYamlError):
        _lire_collecte([{"id": "f", "kind": "content", "path": chemin}], Path("lab.yaml"))


def test_le_fichier_est_montre_ligne_par_ligne_avant_l_accord() -> None:
    contenu = "services:\n  web:\n    image: '[red]nginx'\x1b[2J\n"
    with console.capture() as capture:
        _montrer({"f": {"kind": "content", "path": "compose.yaml", "content": contenu}})
    sortie = capture.get()

    assert "  web:\n" in sortie
    # Ni balisage interprété, ni séquence de terminal exécutée.
    assert "[red]nginx" in sortie
    assert "\\x1b[2J" in sortie
