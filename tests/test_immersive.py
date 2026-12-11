"""Le mode immersif ne lance ni shell interprété ni commande de validation au démarrage."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import Mock

import pytest

from dsoxlab.models.lab import LabDefinition, ValidationConfig
from dsoxlab.models.runtime import RuntimeConfig, RuntimeType, Target
from dsoxlab.runtimes.base import SessionSpec
from dsoxlab.services import immersive


def _lab(root: Path) -> LabDefinition:
    return LabDefinition(
        id="demo-vm", title="Demo", level="l1", skills=["s"],
        runtime=RuntimeConfig(
            type=RuntimeType.VM,
            targets=[Target(name="first", host="first.lab"),
                     Target(name="second", host="second.lab")],
        ),
        distros=["alma9"], doc_url="https://example.test/doc",
        validation=ValidationConfig(), path=root,
    )


def test_layout_preserves_argv_and_suspends_check(tmp_path: Path) -> None:
    root = tmp_path / 'catalogue avec "guillemets"'
    proxy = 'ProxyCommand=ssh -W %h:%p jump'
    spec = SessionSpec(command=["ssh", "-o", proxy, "ansible@second.lab"])
    layout = immersive.construire_layout(root, "demo-vm", "second", spec)
    assert layout.count('command="ssh"') == 1
    assert json.dumps(str(root), ensure_ascii=False) in layout
    assert json.dumps(proxy) in layout
    assert '"check" "demo-vm" "--target" "second"' in layout
    assert '"course" "demo-vm"' in layout
    assert '"challenge" "demo-vm"' in layout
    assert layout.count("start_suspended=true") == 1
    assert "stacked=true" in layout
    assert "focus=true" in layout


def test_rejects_control_characters(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        immersive.construire_layout(
            tmp_path, "id\n", "second", SessionSpec(command=["ssh", "host"]),
        )


def test_draft_course_uses_existing_permission(tmp_path: Path) -> None:
    layout = immersive.construire_layout(
        tmp_path, "id", "second", SessionSpec(command=["ssh", "host"]), draft=True,
    )
    assert '"--drafts"' in layout


def test_missing_zellij_is_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(immersive.shutil, "which", lambda name: None)
    with pytest.raises(RuntimeError):
        immersive.verifier()


def test_no_nested_session(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(immersive.shutil, "which", lambda name: "/usr/bin/zellij")
    monkeypatch.setenv("ZELLIJ", "0")
    with pytest.raises(RuntimeError):
        immersive.verifier()


def test_no_noninteractive_session(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(immersive.shutil, "which", lambda name: "/usr/bin/zellij")
    monkeypatch.delenv("ZELLIJ", raising=False)
    monkeypatch.setattr(immersive.sys.stdin, "isatty", lambda: False)
    with pytest.raises(RuntimeError):
        immersive.verifier()


def test_launch_uses_selected_target_and_removes_private_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    spec = Mock(return_value=SessionSpec(command=["ssh", "ansible@second.lab"]))
    monkeypatch.setattr(immersive.VmRuntime, "session_spec", spec)
    created: list[Path] = []

    def launch(argv, **kwargs):
        config = Path(argv[argv.index("--config") + 1])
        layout = Path(argv[argv.index("--layout") + 1])
        assert Path(argv[argv.index("--config-dir") + 1]) == config.parent
        created.extend([config, layout])
        assert config.is_file() and layout.is_file()
        assert "clear-defaults=true" in config.read_text(encoding="utf-8")
        assert "session_serialization false" in config.read_text(encoding="utf-8")
        assert kwargs["env"]["DSOXLAB_TARGET"] == "second"
        assert kwargs["cwd"] == tmp_path
        assert '"ansible@second.lab"' in layout.read_text(encoding="utf-8")
        return Mock(returncode=0)

    monkeypatch.setattr(immersive.subprocess, "run", launch)
    lab = _lab(tmp_path)
    immersive.ouvrir("/usr/bin/zellij", tmp_path, lab, "second")
    spec.assert_called_once_with(lab, target_name="second")
    assert len(created) == 2
    assert not any(path.exists() for path in created)


def test_a_failed_zellij_exit_is_not_a_success(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        immersive.VmRuntime, "session_spec",
        Mock(return_value=SessionSpec(command=["ssh", "host"])),
    )
    monkeypatch.setattr(immersive.subprocess, "run", Mock(return_value=Mock(returncode=1)))
    with pytest.raises(RuntimeError):
        immersive.ouvrir("/usr/bin/zellij", tmp_path, _lab(tmp_path), "second")


def test_shell_session_uses_workdir_and_isolated_env(tmp_path: Path) -> None:
    lab = _lab(tmp_path)
    lab.runtime = RuntimeConfig(type=RuntimeType.SHELL, workdir="challenge/work")
    target, name, spec, additional = immersive._sessions(lab, None)
    assert target is None
    assert spec.cwd == (tmp_path / "challenge/work").resolve()
    assert additional == ()
    layout = immersive.construire_layout(tmp_path, lab.id, target, spec, primary_name=name)
    assert '"--target"' not in layout
    assert 'command="env"' in layout
    assert layout.count("DSOXLAB_LAB_SESSION=demo-vm") == 1


def test_multi_host_session_uses_only_selected_roles(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    lab = _lab(tmp_path)
    lab.runtime.targets[1].roles = {"server": "third.lab", "duplicate": "second.lab"}
    primary = Mock(return_value=SessionSpec(command=["ssh", "second.lab"]))
    role = Mock(return_value=SessionSpec(command=["ssh", "third.lab"]))
    monkeypatch.setattr(immersive.VmRuntime, "session_spec", primary)
    monkeypatch.setattr(immersive.VmRuntime, "host_session_spec", role)
    target, name, spec, extra = immersive._sessions(lab, "second")
    assert target == "second"
    assert [host for host, _ in extra] == ["third.lab"]
    role.assert_called_once_with(lab, "third.lab")
    layout = immersive.construire_layout(
        tmp_path, lab.id, target, spec, additional=extra, primary_name=name,
    )
    assert layout.count('command="ssh"') == 2
    assert "first.lab" not in layout


def test_local_vm_retains_local_shell_and_target(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    lab = _lab(tmp_path)
    lab.runtime.session = "local"
    local = SessionSpec(command=["bash"], cwd=tmp_path, env={"DSOXLAB_LAB_SESSION": lab.id})
    monkeypatch.setattr(immersive.VmRuntime, "session_spec", Mock(return_value=local))
    monkeypatch.setattr(immersive.VmRuntime, "host_session_spec",
                        Mock(return_value=SessionSpec(command=["ssh", "second.lab"])))
    target, name, spec, extra = immersive._sessions(lab, "second")
    assert target == "second"
    assert spec == local
    assert [host for host, _ in extra] == ["second.lab"]
    layout = immersive.construire_layout(
        tmp_path, lab.id, target, spec, additional=extra, primary_name=name,
    )
    assert '"--target" "second"' in layout
    assert 'command="env"' in layout
    assert 'command="ssh"' in layout


def test_workspace_theme_and_fullscreen(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(immersive.VARIABLE_THEME, "light")
    spec = SessionSpec(command=["bash"])
    layout = immersive.construire_layout(
        tmp_path, "demo", None, spec, plugin=tmp_path / "dsoxlab-ui.wasm",
    )
    assert 'theme "light"' in layout
    config = immersive.construire_config(spec, tmp_path)
    assert 'bind "F5" { ToggleFocusFullscreen; }' in config
    monkeypatch.setenv(immersive.VARIABLE_THEME, 'invalid"\n')
    assert immersive.theme_actif() == "dark"


def test_the_dashboard_may_ask_for_the_layout_inside_zellij(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(immersive.shutil, "which", lambda name: "/usr/bin/zellij")
    monkeypatch.setattr(immersive.sys.stdin, "isatty", lambda: True, raising=False)
    monkeypatch.setattr(immersive.sys.stdout, "isatty", lambda: True, raising=False)
    monkeypatch.setenv("ZELLIJ", "0")
    monkeypatch.delenv(immersive.VARIABLE_FICHIER_DISPOSITION, raising=False)
    with pytest.raises(RuntimeError):
        immersive.verifier()
    monkeypatch.setenv(immersive.VARIABLE_FICHIER_DISPOSITION, str(tmp_path / "layout.kdl"))
    assert immersive.verifier() == "/usr/bin/zellij"
