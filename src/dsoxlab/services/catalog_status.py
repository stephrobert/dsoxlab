"""Catalogue Git status for the workspace, without implicit network traffic."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ..utils.shell import CommandResult, run_command


def _git(root: Path, *args: str, timeout: int = 15) -> CommandResult:
    return run_command(
        ["git", "-C", str(root), *args], check=False, timeout=timeout,
        env={"GIT_TERMINAL_PROMPT": "0", "GIT_OPTIONAL_LOCKS": "0"},
    )


def status(root: Path) -> dict[str, Any]:
    """Compare local HEAD to the last fetched upstream, never to an assumed main."""
    head = _git(root, "rev-parse", "--verify", "HEAD")
    result: dict[str, Any] = {"revision": None, "state": "unknown", "ahead": None,
                              "behind": None, "dirty": None}
    if not head.ok:
        return result
    result["revision"] = head.stdout.strip()[:12]
    dirty = _git(root, "status", "--porcelain", "--untracked-files=no")
    if dirty.ok:
        result["dirty"] = bool(dirty.stdout.strip())
    counts = _git(root, "rev-list", "--left-right", "--count", "HEAD...@{upstream}")
    if not counts.ok:
        return result
    try:
        ahead, behind = map(int, counts.stdout.split())
    except ValueError:
        return result
    result.update(ahead=ahead, behind=behind)
    result["state"] = ("diverged" if ahead and behind else "behind" if behind
                       else "ahead" if ahead else "current")
    return result


def fetch(root: Path) -> bool:
    """Explicit network check; fetch configured upstream, never merge/reset."""
    branch = _git(root, "symbolic-ref", "--quiet", "--short", "HEAD")
    if not branch.ok:
        return False
    remote = _git(root, "config", "--get", f"branch.{branch.stdout.strip()}.remote")
    if not remote.ok:
        return False
    name = remote.stdout.strip()
    if not name or name.startswith("-") or name == ".":
        return False
    return _git(root, "fetch", "--no-tags", "--no-recurse-submodules", "--", name,
                timeout=60).ok
