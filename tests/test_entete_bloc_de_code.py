"""Un bloc de code Markdown montre son langage et son titre (#494).

``title="/etc/exports"`` dit à l'apprenant quel fichier modifier. Rich ne garde
du bloc que son langage, et seulement pour colorer : le titre disparaissait de
`course` et de `challenge`. Le plugin du `tui` a les mêmes cas dans ses tests
Rust (`plugins/zellij-dsoxlab/src/markdown.rs`).
"""

from __future__ import annotations

import io
from pathlib import Path

import pytest
from rich.console import Console
from typer.testing import CliRunner

from dsoxlab.cli import app
from dsoxlab.reporting.markdown import MarkdownDeLab, entete_de_bloc


@pytest.mark.parametrize(
    ("info", "attendu"),
    [
        ("", ("", "")),
        ("bash", ("bash", "")),
        ('text title="/etc/exports"', ("text", "/etc/exports")),
        ('text title="Extrait de la sortie"', ("text", "Extrait de la sortie")),
        ("ini title='/etc/samba/smb.conf'", ("ini", "/etc/samba/smb.conf")),
        ("yaml title=compose.yaml", ("yaml", "compose.yaml")),
        ('yaml {2-3} title="a.yaml" showLineNumbers', ("yaml", "a.yaml")),
        # Sans langage, l'attribut ne doit pas passer pour un langage.
        ('title="/etc/fstab"', ("", "/etc/fstab")),
        # Un autre attribut qui finit par « title » n'est pas le titre.
        ('bash subtitle="non"', ("bash", "")),
        ('bash title=""', ("bash", "")),
        # Guillemet jamais refermé : rien d'inventé, et pas d'erreur.
        ('bash title="/etc/x', ("bash", "")),
    ],
)
def test_lecture_de_l_entete(info: str, attendu: tuple[str, str]) -> None:
    assert entete_de_bloc(info) == attendu


def _rendu(source: str, largeur: int = 60) -> list[str]:
    sortie = io.StringIO()
    Console(file=sortie, width=largeur).print(MarkdownDeLab(source))
    return [ligne.rstrip() for ligne in sortie.getvalue().splitlines()]


def test_le_langage_et_le_titre_precedent_le_code() -> None:
    lignes = _rendu('```text title="/etc/exports"\n/srv  127.0.0.0/8(rw)\n```\n')
    entete = next(i for i, ligne in enumerate(lignes) if "/etc/exports" in ligne)
    assert "text" in lignes[entete]
    assert "/srv  127.0.0.0/8(rw)" in lignes[entete + 1]


def test_un_bloc_sans_titre_montre_son_langage() -> None:
    lignes = _rendu("```bash\nls -la\n```\n")
    assert any(ligne.strip() == "bash" for ligne in lignes)


def test_un_bloc_nu_n_a_pas_d_entete() -> None:
    assert [ligne.strip() for ligne in _rendu("```\nls -la\n```\n") if ligne.strip()] == ["ls -la"]


def test_un_titre_long_se_replie_sans_rien_perdre() -> None:
    titre = "/etc/systemd/system/multi-user.target.wants/un-service-au-nom-long.service"
    lignes = _rendu(f'```ini title="{titre}"\n[Unit]\n```\n', largeur=30)
    assert titre in "".join(ligne.strip() for ligne in lignes)
    assert all(len(ligne) <= 30 for ligne in lignes)


def test_un_titre_ne_pilote_ni_le_terminal_ni_le_balisage() -> None:
    texte = "\n".join(_rendu('```text title="[red]a\x1b[2Jb[/red]"\nx\n```\n'))
    assert "\x1b" not in texte
    assert "[red]a" in texte


@pytest.fixture
def depot(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    lab = tmp_path / "labs" / "l2" / "nfs"
    (lab / "challenge" / "tests").mkdir(parents=True)
    (tmp_path / "meta.yml").write_text(
        "repo:\n  id: t\n  category: l2\nsections:\n  - id: l2\n    title: L2\n    labs: [l2/nfs]\n",
        encoding="utf-8",
    )
    (lab / "lab.yaml").write_text(
        "id: nfs\ntitle: NFS\nlevel: l2\nskills: [a]\ndistros: [x]\n"
        "doc_url: https://exemple.test/\nruntime:\n  type: shell\n  workdir: challenge/work\n",
        encoding="utf-8",
    )
    bloc = '\n\n```text title="{}"\n/srv *(ro)\n```\n'
    (lab / "README.md").write_text("# NFS\n\n## One" + bloc.format("/etc/exports"), encoding="utf-8")
    (lab / "challenge" / "README.md").write_text("# Mission" + bloc.format("/etc/fstab"), encoding="utf-8")
    monkeypatch.setenv("LAB_HOME", str(tmp_path))
    monkeypatch.setenv("DSOXLAB_LANG", "en")
    return tmp_path


@pytest.mark.parametrize(
    ("commande", "titre"),
    [
        (["course", "nfs"], "/etc/exports"),
        (["course", "nfs", "--section", "1"], "/etc/exports"),
        (["challenge", "nfs"], "/etc/fstab"),
    ],
)
def test_les_commandes_montrent_le_titre(depot: Path, commande: list[str], titre: str) -> None:
    resultat = CliRunner().invoke(app, commande)
    assert resultat.exit_code == 0, resultat.output
    assert titre in resultat.output
