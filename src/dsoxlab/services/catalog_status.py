"""Catalogue Git status for the workspace, without implicit network traffic."""
from __future__ import annotations

import hashlib
import json
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ..config import xdg_state_home
from ..utils.fichiers import ecrire_atomiquement
from ..utils.shell import CommandResult, run_command


# These repository-local overrides can redirect Git away from the selected
# catalogue when the dashboard was launched from a Git hook or another repo.
_REPOSITORY_ENV = frozenset({
    "GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE",
    "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_NAMESPACE", "GIT_SHALLOW_FILE", "GIT_IMPLICIT_WORK_TREE",
    "GIT_PREFIX", "GIT_INTERNAL_SUPER_PREFIX", "GIT_GRAFT_FILE",
})


def _git(root: Path, *args: str, timeout: int = 15) -> CommandResult:
    # Preserve user Git configuration, PATH, HOME, SSH agent and proxies.
    # Do not let inherited repository paths bypass the explicit -C root.
    env = {key: value for key, value in os.environ.items() if key not in _REPOSITORY_ENV}
    env.update(GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0")
    return run_command(
        ["git", "-C", str(root), *args], check=False, timeout=timeout, env=env,
    )


def _receipt_path(root: Path) -> Path:
    key = hashlib.sha256(str(root.resolve()).encode()).hexdigest()
    return xdg_state_home() / "dsoxlab" / "catalog-checks" / f"{key}.json"


def _identity(root: Path) -> str | None:
    # Bind the receipt to the configured upstream and remote URL without
    # storing or returning the URL, which might contain credentials.
    upstream = _git(root, "rev-parse", "--symbolic-full-name", "@{upstream}")
    branch = _git(root, "symbolic-ref", "--quiet", "--short", "HEAD")
    if not upstream.ok or not branch.ok:
        return None
    remote = _git(root, "config", "--get", f"branch.{branch.stdout.strip()}.remote")
    if not remote.ok:
        return None
    name = remote.stdout.strip()
    if not name or name.startswith("-") or name == ".":
        return None
    url = _git(root, "remote", "get-url", name)
    if not url.ok:
        return None
    return hashlib.sha256(json.dumps([upstream.stdout.strip(), branch.stdout.strip(),
                                     name, url.stdout.strip()]).encode()).hexdigest()


def _read_receipt(root: Path, identity: str | None) -> dict[str, Any]:
    empty: dict[str, Any] = {"checked_at": None, "check_ok": None}
    if identity is None:
        return empty
    try:
        doc = json.loads(_receipt_path(root).read_text(encoding="utf-8"))
        if doc["identity"] != identity or type(doc["ok"]) is not bool:
            return empty
        stamp = datetime.fromisoformat(doc["at"])
        if stamp.tzinfo is None or stamp > datetime.now(UTC):
            return empty
        return {"checked_at": stamp.isoformat(timespec="seconds"), "check_ok": doc["ok"]}
    except (OSError, ValueError, TypeError, KeyError):
        return empty


def _record(root: Path, identity: str | None, ok: bool) -> None:
    if identity is None:
        return
    try:
        ecrire_atomiquement(_receipt_path(root), json.dumps({
            "identity": identity, "at": datetime.now(UTC).isoformat(timespec="seconds"), "ok": ok,
        }), mode=0o600)
    except OSError:
        # A failed receipt write must not change the result of git fetch.
        return


def status(root: Path) -> dict[str, Any]:
    """Compare local HEAD to the last fetched upstream, never to an assumed main."""
    head = _git(root, "rev-parse", "--verify", "HEAD")
    result: dict[str, Any] = {"revision": None, "state": "unknown", "ahead": None,
                              "behind": None, "dirty": None,
                              **_read_receipt(root, _identity(root))}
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


def _fetch(root: Path) -> bool:
    """Fetch configured upstream, never merge/reset."""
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


def fetch(root: Path) -> bool:
    identity = _identity(root)
    ok = _fetch(root)
    if identity is not None and _identity(root) == identity:
        _record(root, identity, ok)
    return ok


def due(root: Path, hours: int) -> bool:
    """Rate limit opt-in network checks, including failed attempts."""
    identity = _identity(root)
    if identity is None:
        return False
    stamp = _read_receipt(root, identity)["checked_at"]
    return stamp is None or (datetime.now(UTC) - datetime.fromisoformat(stamp)).total_seconds() >= hours * 3600
