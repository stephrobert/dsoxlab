"""Resume is deliberately reconnect-only: no setup, no provisioning, no repair."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import Mock

import pytest
from typer.testing import CliRunner

from dsoxlab.cli import app
from dsoxlab.cli import parcours
from dsoxlab.config import set_active_lab
from dsoxlab.models.lab import LabDefinition, ValidationConfig
from dsoxlab.models.runtime import RuntimeConfig, RuntimeType, Target
from dsoxlab.services import immersive, reprise
from dsoxlab.services.lab_state import marquer_nettoye

runner = CliRunner()


@pytest.fixture
def catalog(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("LAB_HOME", str(tmp_path))
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("DSOXLAB_LANG", "en")
    monkeypatch.delenv("DSOXLAB_PROVIDER", raising=False)
    monkeypatch.delenv("DSOXLAB_TARGET", raising=False)
    (tmp_path / "meta.yml").write_text(
        "repo:\n  id: resume-demo\n  category: demo\n"
        "infra:\n  provider: kvm\n  network: demo\n  cidr: 10.10.10.0/24\n"
        "  hosts:\n    - name: one.lab\n      distro: alma10\n"
        "    - name: two.lab\n      distro: alma10\n",
        encoding="utf-8",
    )
    lab = tmp_path / "labs" / "demo" / "shell"
    (lab / "challenge" / "work").mkdir(parents=True)
    (lab / "challenge" / "tests").mkdir()
    (lab / "lab.yaml").write_text(
        "id: shell-demo\ntitle: Demo\nlevel: l1\nskills: [demo]\n"
        "distros: [any]\ndoc_url: https://example.test/doc\n"
        "runtime:\n  type: shell\n  workdir: challenge/work\n",
        encoding="utf-8",
    )
    return tmp_path


def shell_lab(root: Path) -> LabDefinition:
    return LabDefinition(
        id="shell-demo", title="Demo", level="l1", skills=["demo"],
        distros=["any"], doc_url="https://example.test/doc",
        runtime=RuntimeConfig(type=RuntimeType.SHELL, workdir="challenge/work"),
        validation=ValidationConfig(), path=root / "labs" / "demo" / "shell",
    )


def vm_lab(root: Path) -> LabDefinition:
    return LabDefinition(
        id="vm-demo", title="Demo", level="l1", skills=["demo"],
        distros=["alma10"], doc_url="https://example.test/doc",
        runtime=RuntimeConfig(type=RuntimeType.VM, targets=[
            Target(name="first", host="one.lab"), Target(name="second", host="two.lab"),
        ]),
        validation=ValidationConfig(), path=root / "labs" / "demo" / "vm",
    )


def prepare(root: Path, lab: LabDefinition, target: str | None = None) -> None:
    set_active_lab(root, lab.id)
    reprise.enregistrer(root, lab, target)


def test_resume_preserves_work_and_does_not_run_setup(
    catalog: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    lab = shell_lab(catalog)
    prepare(catalog, lab)
    work = lab.path / "challenge" / "work"
    written = work / "main.tf"
    written.write_text("learner work", encoding="utf-8")
    setup = Mock(side_effect=AssertionError("setup forbidden"))
    ensure = Mock(side_effect=AssertionError("service startup forbidden"))
    launch = Mock(return_value=Mock(returncode=0))
    monkeypatch.setattr(parcours, "run_lab", setup)
    monkeypatch.setattr(parcours, "_ensure_services", ensure)
    monkeypatch.setattr(parcours.subprocess, "run", launch)
    result = runner.invoke(app, ["resume"])
    assert result.exit_code == 0, result.output
    assert written.read_text(encoding="utf-8") == "learner work"
    setup.assert_not_called()
    ensure.assert_not_called()
    assert launch.call_args.kwargs["cwd"] == work
    assert launch.call_args.kwargs["env"]["DSOXLAB_LAB_SESSION"] == lab.id


def test_resume_immersive_reopens_without_setup(
    catalog: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    lab = shell_lab(catalog)
    prepare(catalog, lab)
    launch = Mock()
    monkeypatch.setattr(immersive, "verifier_lab", lambda _lab: "/usr/bin/zellij")
    monkeypatch.setattr(immersive, "ouvrir", launch)
    result = runner.invoke(app, ["resume", "--immersive"])
    assert result.exit_code == 0, result.output
    launch.assert_called_once()
    assert launch.call_args.args[2].id == lab.id
    assert launch.call_args.args[3] is None


def test_missing_marker_refuses(catalog: Path) -> None:
    result = runner.invoke(app, ["resume"])
    assert result.exit_code == 2


def test_cleaned_lab_refuses(catalog: Path) -> None:
    lab = shell_lab(catalog)
    prepare(catalog, lab)
    marquer_nettoye(catalog, lab.id)
    with pytest.raises(RuntimeError):
        reprise.verifier(catalog, lab, reprise.lire(catalog))


def test_changed_active_lab_refuses(catalog: Path) -> None:
    lab = shell_lab(catalog)
    prepare(catalog, lab)
    set_active_lab(catalog, "other")
    with pytest.raises(RuntimeError):
        reprise.verifier(catalog, lab, reprise.lire(catalog))


def test_replaced_directory_refuses(catalog: Path) -> None:
    lab = shell_lab(catalog)
    prepare(catalog, lab)
    work = lab.path / "challenge" / "work"
    work.rename(work.with_name("old-work"))
    work.mkdir()
    with pytest.raises(RuntimeError):
        reprise.verifier(catalog, lab, reprise.lire(catalog))


def test_vm_preserves_explicit_target_and_refuses_changed_state(
    catalog: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    lab = vm_lab(catalog)
    state = catalog / "state" / "dsoxlab" / "resume-demo" / "terraform" / "kvm" / "terraform.tfstate"
    state.parent.mkdir(parents=True)
    state.write_text('{"serial": 1}', encoding="utf-8")
    prepare(catalog, lab, "second")
    record = reprise.lire(catalog)
    assert record.target == "second"
    assert record.provider == "kvm"
    monkeypatch.setenv("DSOXLAB_TARGET", "first")
    reprise.verifier(catalog, lab, record)
    state.write_text('{"serial": 2}', encoding="utf-8")
    with pytest.raises(RuntimeError):
        reprise.verifier(catalog, lab, record)


def test_invalidation_removes_marker(catalog: Path) -> None:
    prepare(catalog, shell_lab(catalog))
    reprise.invalider(catalog)
    with pytest.raises(RuntimeError):
        reprise.lire(catalog)
