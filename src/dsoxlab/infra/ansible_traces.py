"""Private, bounded, local Ansible traces. No inventory or environment dump."""
from __future__ import annotations

import logging
import os
import re
import stat
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from ..config import xdg_state_home
from ..preferences import get
from ..utils.fichiers import ecrire_atomiquement

logger = logging.getLogger(__name__)


def directory() -> Path:
    return xdg_state_home() / "dsoxlab" / "ansible"


def _private_directory() -> Path:
    base = directory()
    base.mkdir(mode=0o700, parents=True, exist_ok=True)
    metadata = base.lstat()
    if not stat.S_ISDIR(metadata.st_mode) or metadata.st_uid != os.getuid():
        raise OSError("Untrusted trace directory")
    # Older releases created this directory with the default umask.
    base.chmod(0o700)
    return base


def _bounded(text: str, limit: int) -> str:
    raw = text.encode("utf-8", errors="replace")
    if len(raw) <= limit:
        return text
    marker = b"\n[... truncated; last output retained ...]\n"
    half = (limit - len(marker)) // 2
    return (raw[:half] + marker + raw[-half:]).decode("utf-8", errors="ignore")


def _rotate(base: Path, keep: Path, count: int) -> None:
    # Only files owned by this user, created by this trace writer. Never
    # delete legacy logs or any arbitrary files placed in the directory.
    candidates = []
    for path in base.glob("run-*.log"):
        metadata = path.lstat()
        if path != keep and stat.S_ISREG(metadata.st_mode) and metadata.st_uid == os.getuid():
            candidates.append((metadata.st_mtime_ns, path))
    for _, old in sorted(candidates, reverse=True)[count - 1:]:
        old.unlink(missing_ok=True)


def save(playbook: Path, text: str, *, status: str, rc: int | None) -> Path | None:
    """Best-effort local trace, including failures without runner stdout.

    Full output may contain sensitive data despite Ansible's no_log. Never
    upload it or automatically append it to support reports.
    """
    try:
        base = _private_directory()
        when = datetime.now(tz=UTC).strftime("%Y%m%dT%H%M%S.%fZ")
        name = re.sub(r"[^a-zA-Z0-9._-]", "_", f"{playbook.parent.name}-{playbook.stem}")[:96]
        path = base / f"run-{when}-{name}-{uuid4().hex}.log"
        limit = int(get("logging.ansible_max_kib")) * 1024
        header = f"Ansible: {name}\nStatus: {status}\nExit code: {rc}\nLocal sensitive trace; review before sharing.\n\n"
        ecrire_atomiquement(path, header + _bounded(text, limit - len(header.encode())), mode=0o600)
    except OSError:
        logger.warning("Could not save Ansible diagnostic")
        return None
    try:
        _rotate(base, path, int(get("logging.ansible_max_files")))
    except OSError:
        logger.warning("Could not rotate Ansible diagnostics")
    return path
