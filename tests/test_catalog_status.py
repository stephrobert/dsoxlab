"""Real local Git repositories: check updates without touching learner files."""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from dsoxlab.services import catalog_status

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="Git required")


def _git(root: Path, *args: str) -> str:
    return subprocess.check_output(["git", "-C", str(root), *args], text=True,
                                   stderr=subprocess.DEVNULL).strip()


def test_fetch_does_not_change_worktree(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    remote = tmp_path / "upstream"
    remote.mkdir()
    _git(remote, "init", "--initial-branch=training")
    _git(remote, "config", "user.email", "test@example.invalid")
    _git(remote, "config", "user.name", "Test")
    (remote / "README.md").write_text("first", encoding="utf-8")
    _git(remote, "add", "README.md")
    _git(remote, "commit", "-m", "first")
    local = tmp_path / "local"
    _git(tmp_path, "clone", str(remote), str(local))
    original = _git(local, "rev-parse", "HEAD")
    (remote / "README.md").write_text("second", encoding="utf-8")
    _git(remote, "commit", "-am", "second")
    (local / "README.md").write_text("learner work", encoding="utf-8")
    assert catalog_status.status(local)["state"] == "current"
    assert catalog_status.due(local, 24)
    assert catalog_status.fetch(local)
    status = catalog_status.status(local)
    assert status["state"] == "behind"
    assert status["behind"] == 1
    assert status["dirty"] is True
    assert status["check_ok"] is True
    assert status["checked_at"]
    assert not catalog_status.due(local, 24)
    assert _git(local, "rev-parse", "HEAD") == original
    assert (local / "README.md").read_text(encoding="utf-8") == "learner work"
    receipt = catalog_status._receipt_path(local)
    assert receipt.stat().st_mode & 0o777 == 0o600
    assert str(remote) not in receipt.read_text(encoding="utf-8")
    _git(local, "remote", "set-url", "origin", str(tmp_path / "missing"))
    assert catalog_status.status(local)["checked_at"] is None
    assert not catalog_status.fetch(local)
    assert catalog_status.status(local)["check_ok"] is False
    assert not catalog_status.due(local, 24)


def test_git_preserves_environment(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from dsoxlab.utils.shell import CommandResult

    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("SSH_AUTH_SOCK", str(tmp_path / "agent.sock"))
    monkeypatch.setenv("GIT_TERMINAL_PROMPT", "1")
    monkeypatch.setenv("GIT_OPTIONAL_LOCKS", "1")
    monkeypatch.setenv("GIT_DIR", str(tmp_path / "other.git"))
    monkeypatch.setenv("GIT_WORK_TREE", str(tmp_path / "other"))
    captured: dict[str, str] = {}

    def fake_run(cmd: list[str], *, check: bool, timeout: int,
                 env: dict[str, str]) -> CommandResult:
        assert cmd == ["git", "-C", str(tmp_path), "status"]
        assert not check
        assert timeout == 15
        captured.update(env)
        return CommandResult(0, "", "")

    monkeypatch.setattr(catalog_status, "run_command", fake_run)
    assert catalog_status._git(tmp_path, "status").ok
    assert captured["HOME"] == str(tmp_path)
    assert captured["SSH_AUTH_SOCK"] == str(tmp_path / "agent.sock")
    assert captured["GIT_TERMINAL_PROMPT"] == "0"
    assert captured["GIT_OPTIONAL_LOCKS"] == "0"
    assert "GIT_DIR" not in captured
    assert "GIT_WORK_TREE" not in captured
