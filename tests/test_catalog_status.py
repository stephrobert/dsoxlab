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
