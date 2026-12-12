"""`dsoxlab tui` sans Zellij dit comment l'installer, et `doctor --fix --zellij`
n'installe que lui.

Le parcours visé est celui d'un débutant qui veut l'espace de formation : avant
0.13.1, le refus parlait de `--immersive`, une option qu'il n'avait pas tapée,
et le seul remède proposé, `doctor --fix --clients`, installait aussi Docker et
Incus par sudo.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from dsoxlab.cli import app, diagnostic
from dsoxlab.i18n import _
from dsoxlab.services import doctor as service_doctor
from dsoxlab.services import immersive, zellij_install
from dsoxlab.services.doctor import DoctorReport
from dsoxlab.services.doctor_controles import outillage
from dsoxlab.services.doctor_controles.remedes import Remede
from dsoxlab.utils.shell import CommandResult

runner = CliRunner()


def _texte(resultat: object) -> str:
    return " ".join(resultat.output.split())  # type: ignore[attr-defined]


@pytest.fixture(autouse=True)
def environnement(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LAB_HOME", str(tmp_path))
    monkeypatch.setenv("DSOXLAB_LANG", "en")
    for variable in ("XDG_STATE_HOME", "XDG_CACHE_HOME", "XDG_DATA_HOME"):
        monkeypatch.setenv(variable, str(tmp_path / variable.lower()))
    monkeypatch.delenv("ZELLIJ", raising=False)
    monkeypatch.delenv(immersive.VARIABLE_FICHIER_DISPOSITION, raising=False)


# ── Les refus de `tui` nomment la commande tapée ─────────────────────────────

def test_tui_sans_zellij_donne_la_commande_qui_l_installe(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(immersive.shutil, "which", lambda nom: None)

    with pytest.raises(RuntimeError) as refus:
        immersive.verifier(espace=True)

    assert "dsoxlab doctor --fix --zellij" in str(refus.value)
    assert "--immersive" not in str(refus.value)


def test_tui_dans_une_session_zellij_nomme_dsoxlab_tui(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(immersive.shutil, "which", lambda nom: f"/usr/bin/{nom}")
    monkeypatch.setenv("ZELLIJ", "0")

    with pytest.raises(RuntimeError) as refus:
        immersive.verifier(espace=True)

    assert "dsoxlab tui" in str(refus.value)
    assert "--immersive" not in str(refus.value)


def test_tui_hors_terminal_parle_de_l_espace_de_formation(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(immersive.shutil, "which", lambda nom: f"/usr/bin/{nom}")
    monkeypatch.setattr(immersive.sys.stdin, "isatty", lambda: False)

    with pytest.raises(RuntimeError) as refus:
        immersive.verifier(espace=True)

    assert str(refus.value) == _("tui_tty")
    assert str(refus.value) != _("immersive_tty")


def test_immersive_garde_ses_propres_messages(monkeypatch: pytest.MonkeyPatch) -> None:
    """Pour `start --immersive`, l'option nommée est bien celle que la personne a tapée."""
    monkeypatch.setattr(immersive.shutil, "which", lambda nom: None)

    with pytest.raises(RuntimeError) as refus:
        immersive.verifier()

    assert "--immersive" in str(refus.value)
    assert "dsoxlab doctor --fix --zellij" in str(refus.value)


def test_la_commande_tui_sort_en_2_avec_le_message(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(immersive.shutil, "which", lambda nom: None)

    resultat = runner.invoke(app, ["tui"])

    assert resultat.exit_code == 2
    assert "dsoxlab doctor --fix --zellij" in _texte(resultat)


# ── doctor --fix --zellij ────────────────────────────────────────────────────

_GIT = Remede("git", ("sudo apt install git",), root=True, tag="git")
_DOCKER = Remede("docker", ("sudo apt install docker",), root=True, tag="docker")


class Diagnostics:
    """Git requis et absent, Docker et Zellij facultatifs et absents.

    Après le premier diagnostic, Zellij est réputé installé : c'est ce que la
    revérification doit constater.
    """

    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        self.monkeypatch = monkeypatch
        self.appels = 0

    def __call__(self, root: Path, meta: object) -> DoctorReport:
        self.appels += 1
        report = DoctorReport()
        report.required.append(service_doctor._check("git", False, "absent", remede=_GIT))
        report.optional.append(service_doctor._check("docker", False, "absent", remede=_DOCKER))
        if self.appels == 1:
            self.monkeypatch.setattr(outillage.shutil, "which", lambda nom: None)
            self.monkeypatch.setattr(zellij_install, "dossier_d_installation",
                                     lambda: Path("/nulle/part"))
            report.optional.append(outillage._check_zellij())
        else:
            report.optional.append(service_doctor._check("zellij", True, "zellij 0.45.1"))
        return report


def test_fix_zellij_n_installe_que_zellij(monkeypatch: pytest.MonkeyPatch) -> None:
    installations: list[str] = []
    lancements: list[list[str]] = []
    playbooks: list[object] = []

    def installer() -> str | None:
        installations.append("zellij")
        return None

    monkeypatch.setattr(zellij_install, "installer", installer)
    monkeypatch.setattr(diagnostic, "collect_checks", Diagnostics(monkeypatch))
    monkeypatch.setattr(diagnostic, "run_command",
                        lambda cmd, **kw: (lancements.append(list(cmd)), CommandResult(0, "", ""))[1])
    monkeypatch.setattr(diagnostic, "_jouer_playbook",
                        lambda *args: (playbooks.append(args), 0)[1])

    resultat = runner.invoke(app, ["doctor", "--fix", "--zellij", "--yes"])
    sortie = _texte(resultat)

    assert resultat.exit_code == 0, sortie
    assert installations == ["zellij"]
    assert lancements == []
    assert playbooks == [], "aucune étape sudo : ni git requis, ni Docker facultatif"
    # Le diagnostic complet s'affiche d'abord, Docker compris : seul le plan
    # annoncé, qui le suit, doit se limiter à Zellij.
    plan = sortie.split("Plan: ", 1)[1]
    assert plan.startswith("1 step(s)"), plan[:80]
    assert "docker" not in plan.lower()
    assert "sudo apt install git" not in plan


def test_fix_zellij_deja_installe_ne_lance_rien(monkeypatch: pytest.MonkeyPatch) -> None:
    installations: list[str] = []

    def diagnostics(root: Path, meta: object) -> DoctorReport:
        report = DoctorReport()
        report.required.append(service_doctor._check("git", False, "absent", remede=_GIT))
        report.optional.append(service_doctor._check("zellij", True, "zellij 0.45.1"))
        return report

    monkeypatch.setattr(zellij_install, "installer", lambda: installations.append("x"))
    monkeypatch.setattr(diagnostic, "collect_checks", diagnostics)

    resultat = runner.invoke(app, ["doctor", "--fix", "--zellij", "--yes"])

    assert resultat.exit_code == 0, _texte(resultat)
    assert installations == []


def test_zellij_sans_fix_est_refuse(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(diagnostic, "collect_checks", lambda root, meta: DoctorReport())

    resultat = runner.invoke(app, ["doctor", "--zellij"])

    assert resultat.exit_code == 1
    assert "add --fix" in _texte(resultat)


@pytest.mark.parametrize("profil", ["--clients", "--all"])
def test_zellij_avec_un_profil_large_est_refuse(monkeypatch: pytest.MonkeyPatch, profil: str) -> None:
    installations: list[str] = []
    monkeypatch.setattr(zellij_install, "installer", lambda: installations.append("x"))
    monkeypatch.setattr(diagnostic, "collect_checks", lambda root, meta: DoctorReport())

    resultat = runner.invoke(app, ["doctor", "--fix", "--zellij", profil, "--yes"])

    assert resultat.exit_code == 1
    assert "--zellij installs Zellij alone" in _texte(resultat)
    assert installations == []


# ── L'installateur ne pose pas un binaire Linux ailleurs ─────────────────────

def test_hors_linux_rien_n_est_telecharge(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    demandes: list[str] = []
    monkeypatch.setattr(zellij_install.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(zellij_install.platform, "machine", lambda: "x86_64")
    monkeypatch.setattr(zellij_install, "_telecharger", demandes.append)

    message = zellij_install.installer(dossier=tmp_path / "bin")

    assert message is not None
    assert "Darwin" in message
    assert demandes == []
    assert not (tmp_path / "bin").exists()


# ── Zellij 0.45.1 ignorait la disposition sur un compte neuf ─────────────────

def test_la_commande_zellij_donne_un_dossier_de_config(tmp_path: Path) -> None:
    """Sans `--config-dir`, Zellij 0.45.1 ouvre un shell nu sur un compte sans ~/.config/zellij."""
    argv = immersive.commande_zellij("zellij", tmp_path, tmp_path / "config.kdl", tmp_path / "layout.kdl")

    assert argv[argv.index("--config-dir") + 1] == str(tmp_path)
    assert argv[argv.index("--layout") + 1] == str(tmp_path / "layout.kdl")


def test_tui_lance_zellij_avec_son_dossier_de_config(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    from dsoxlab.services import workspace

    lancements: list[list[str]] = []

    class Fini:
        returncode = 0
        stdout = ""

    def run(argv: list[str], **kwargs: object) -> Fini:
        lancements.append(list(argv))
        return Fini()

    monkeypatch.setattr(workspace.subprocess, "run", run)
    monkeypatch.chdir(tmp_path)

    workspace._dashboard_session("zellij", tmp_path / "ui.wasm", {}, "", "", "catalogs", "")

    # Depuis #468 : la liste des sessions d'abord, puis la création de la session nommée.
    assert lancements[0][1:] == ["list-sessions", "-n"]
    argv = lancements[-1]
    assert "--config-dir" in argv
    dossier = Path(argv[argv.index("--config-dir") + 1])
    assert Path(argv[argv.index("--new-session-with-layout") + 1]).parent == dossier


def test_doctor_propose_zellij_seul_quand_il_manque(monkeypatch: pytest.MonkeyPatch) -> None:
    def diagnostics(root: Path, meta: object) -> DoctorReport:
        monkeypatch.setattr(outillage.shutil, "which", lambda nom: None)
        monkeypatch.setattr(zellij_install, "dossier_d_installation", lambda: Path("/nulle/part"))
        return DoctorReport(optional=[outillage._check_zellij()])

    monkeypatch.setattr(diagnostic, "collect_checks", diagnostics)

    resultat = runner.invoke(app, ["doctor"])

    assert "dsoxlab doctor --fix --zellij" in _texte(resultat)
