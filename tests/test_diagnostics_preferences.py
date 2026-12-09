"""Preferences and Ansible diagnostics remain usable without Zellij."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from dsoxlab import preferences
from dsoxlab.cli import app
from dsoxlab.infra import ansible_traces
from dsoxlab.infra.ansible import PlaybookResult, detailler, message_echec


@pytest.fixture(autouse=True)
def isolated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    for setting in preferences.SETTINGS.values():
        monkeypatch.delenv(setting.env, raising=False)


def test_prefs_roundtrip_and_override(monkeypatch: pytest.MonkeyPatch) -> None:
    preferences.set_value("ansible.verbosity", "2")
    preferences.set_value("interface.mouse", "false")
    assert preferences.get("ansible.verbosity") == 2
    assert preferences.get("interface.mouse") is False
    assert preferences.chemin().stat().st_mode & 0o777 == 0o600
    monkeypatch.setenv("DSOXLAB_ANSIBLE_VERBOSITY", "3")
    assert preferences.show()["ansible.verbosity"]["source"] == "environment"
    assert preferences.get("ansible.verbosity") == 3
    monkeypatch.delenv("DSOXLAB_ANSIBLE_VERBOSITY")
    preferences.reset("ansible.verbosity")
    assert preferences.get("ansible.verbosity") == 0


def test_invalid_config_is_not_overwritten() -> None:
    path = preferences.chemin()
    path.parent.mkdir(parents=True)
    path.write_text("schema = 99\n", encoding="utf-8")
    assert preferences.get("ansible.verbosity") == 0
    with pytest.raises(ValueError):
        preferences.set_value("ansible.verbosity", "2")
    assert path.read_text(encoding="utf-8") == "schema = 99\n"


@pytest.mark.parametrize("value", ["-1", "4", "true", "1.5", "invalid"])
def test_verbosity_bounds(value: str) -> None:
    with pytest.raises(ValueError):
        preferences.set_value("ansible.verbosity", value)


def test_config_cli_json() -> None:
    runner = CliRunner()
    result = runner.invoke(app, ["config", "set", "ansible.verbosity", "3"])
    assert result.exit_code == 0, result.output
    result = runner.invoke(app, ["config", "show", "--json"])
    assert result.exit_code == 0, result.output
    data = json.loads(result.stdout)
    assert data["settings"]["ansible.verbosity"]["value"] == 3
    assert data["settings"]["ansible.verbosity"]["source"] == "user"


def test_trace_unique_private_and_bounded(tmp_path: Path) -> None:
    preferences.set_value("logging.ansible_max_files", "2")
    preferences.set_value("logging.ansible_max_kib", "64")
    playbook = tmp_path / "setup.yaml"
    first = ansible_traces.save(playbook, "failure", status="failed", rc=2)
    second = ansible_traces.save(playbook, "", status="failed", rc=4)
    third = ansible_traces.save(playbook, "x" * 100000 + "last error", status="failed", rc=2)
    assert first is not None and second is not None and third is not None
    assert len({first, second, third}) == 3
    assert not first.exists()
    assert second.exists()
    assert third.stat().st_mode & 0o777 == 0o600
    assert third.parent.stat().st_mode & 0o777 == 0o700
    assert third.stat().st_size <= 64 * 1024
    assert "last error" in third.read_text(encoding="utf-8")
    assert "Exit code: 4" in second.read_text(encoding="utf-8")


def test_trace_refuses_symlink_directory(tmp_path: Path) -> None:
    base = ansible_traces.directory()
    base.parent.mkdir(parents=True)
    other = tmp_path / "unrelated"
    other.mkdir()
    base.symlink_to(other, target_is_directory=True)
    assert ansible_traces.save(tmp_path / "setup.yaml", "failure", status="failed", rc=2) is None
    assert not list(other.iterdir())


def test_error_message_preserves_stderr() -> None:
    message = message_echec({"msg": "module failed", "stderr": "DNS failure",
                             "invocation": {"module_args": {"private": "do-not-export"}}})
    assert "module failed" in message and "DNS failure" in message
    assert "do-not-export" not in message
    assert "private-value" not in message_echec({"_ansible_no_log": True, "msg": "private-value"})


def test_missing_output_has_explanation() -> None:
    assert detailler(PlaybookResult(rc=4, status="failed")).strip()


def test_logs_list_does_not_read_content(tmp_path: Path) -> None:
    trace = ansible_traces.save(tmp_path / "setup.yaml", "private-value", status="failed", rc=2)
    assert trace is not None
    result = CliRunner().invoke(app, ["logs", "list", "--json"])
    assert result.exit_code == 0, result.output
    assert "private-value" not in result.stdout
    assert json.loads(result.stdout)["traces"][0]["id"] == trace.name
    result = CliRunner().invoke(app, ["logs", "show", trace.name])
    assert result.exit_code == 0, result.output
    assert "private-value" in result.stdout


def test_trace_read_rejects_paths_and_links(tmp_path: Path) -> None:
    trace = ansible_traces.save(tmp_path / "setup.yaml", "one\n\x1b[31mtwo", status="failed", rc=2)
    assert trace is not None
    output = ansible_traces.read_trace(trace.name, lines=1)
    assert "two" in output and "\x1b" not in output
    with pytest.raises(ValueError):
        ansible_traces.read_trace("../secret")
    trace.unlink()
    secret = tmp_path / "secret"
    secret.write_text("hidden", encoding="utf-8")
    trace.symlink_to(secret)
    assert not ansible_traces.list_traces()
    with pytest.raises(OSError):
        ansible_traces.read_trace(trace.name)
