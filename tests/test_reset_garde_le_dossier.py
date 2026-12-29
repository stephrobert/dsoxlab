"""`reset` d'un lab shell garde le dossier de travail (#542).

`ShellRuntime.reset` enchaînait `clean`, qui supprime `<workdir>/`, et `start`,
qui le recrée. Le shell de l'apprenant, ouvert par `run` dans ce dossier, gardait
alors comme répertoire courant un dossier supprimé : `ls` n'y montrait rien, et
`dsoxlab check` sortait en 127 en accusant un binaire absent. C'est pourtant le
geste que les énoncés conseillent, tapé dans le terminal où l'on travaille.

Ces tests jouent le parcours entier dans le même processus : on se place dans le
dossier de travail comme le shell de `run`, on remet le lab à zéro, puis on lit
le fichier de départ par un chemin relatif, sans refaire de `cd`.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

import pytest

from dsoxlab.models.lab import LabDefinition, ValidationConfig
from dsoxlab.models.runtime import RuntimeConfig, RuntimeType
from dsoxlab.runtimes.shell import ShellRuntime


def _lab(tmp_path: Path) -> LabDefinition:
    (tmp_path / "fixtures").mkdir()
    (tmp_path / "fixtures" / "garden.txt").write_text("depart\n", encoding="utf-8")
    return LabDefinition(
        id="demo-lab",
        title="Demo",
        level="l1",
        skills=["s"],
        runtime=RuntimeConfig(
            type=RuntimeType.SHELL, workdir="challenge/work", fixtures=["garden.txt"]
        ),
        distros=["alma10"],
        doc_url="https://example.test/doc",
        validation=ValidationConfig(),
        path=tmp_path,
    )


@pytest.fixture
def revenir() -> Iterator[None]:
    """Le test change de répertoire courant, comme le shell de `run` : on le rend."""
    avant = Path.cwd()
    yield
    os.chdir(avant)


@pytest.mark.usefixtures("revenir")
def test_le_shell_du_lab_lit_le_fichier_de_depart_apres_reset(tmp_path: Path) -> None:
    lab = _lab(tmp_path)
    runtime = ShellRuntime()
    runtime.start(lab)
    work = tmp_path / "challenge" / "work"
    os.chdir(work)
    Path("garden.txt").write_text("travail de l'apprenant\n", encoding="utf-8")
    Path("brouillon.txt").write_text("à jeter\n", encoding="utf-8")

    runtime.reset(lab)

    # Sans nouveau `cd` : le répertoire courant doit toujours exister.
    assert Path.cwd() == work
    assert Path("garden.txt").read_text(encoding="utf-8") == "depart\n"
    assert sorted(p.name for p in Path().iterdir()) == ["garden.txt"]


def test_reset_garde_le_meme_dossier(tmp_path: Path) -> None:
    lab = _lab(tmp_path)
    runtime = ShellRuntime()
    runtime.start(lab)
    work = tmp_path / "challenge" / "work"
    (work / "sous-dossier").mkdir()
    (work / "sous-dossier" / "note.txt").write_text("x", encoding="utf-8")
    # Un numéro d'inode ne prouve rien : le système redonne volontiers le même
    # au dossier recréé. Un descripteur ouvert avant le reset, lui, reste
    # attaché à l'ancien dossier : il ne voit le fichier de départ que si c'est
    # le même dossier.
    fd = os.open(work, os.O_RDONLY)
    try:
        runtime.reset(lab)
        vus = sorted(os.listdir(fd))  # noqa: PTH208 (lister par descripteur, Path ne le sait pas)
    finally:
        os.close(fd)

    assert vus == ["garden.txt"]
    assert not (work / "sous-dossier").exists()


def test_reset_recree_un_dossier_absent(tmp_path: Path) -> None:
    lab = _lab(tmp_path)
    runtime = ShellRuntime()

    runtime.reset(lab)

    assert (tmp_path / "challenge" / "work" / "garden.txt").read_text(encoding="utf-8") == "depart\n"


def test_clean_supprime_toujours_le_dossier(tmp_path: Path) -> None:
    """`clean` retire le lab : lui supprime bien le dossier, c'est son rôle."""
    lab = _lab(tmp_path)
    runtime = ShellRuntime()
    runtime.start(lab)

    runtime.clean(lab)

    assert not (tmp_path / "challenge" / "work").exists()
