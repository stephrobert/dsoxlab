"""Conservative resume contract: one last successfully prepared lab per catalog.

A resume marker is not a score, nor proof that external systems were not
modified. It is an explicit record of the preparation that just succeeded.
No setup, service start, provisioning or reset is ever performed here.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path

from ..config import read_context, xdg_state_home
from ..discovery.repo import read_repo_metadata
from ..i18n import _
from ..locking import lock_identity
from ..models.lab import LabDefinition
from ..models.runtime import RuntimeType
from ..runtimes import services
from ..runtimes.vm import resoudre_target
from ..utils.fichiers import ecrire_atomiquement
from .lab_state import est_nettoye


@dataclass(frozen=True)
class Preparation:
    lab: str
    target: str | None
    provider: str | None
    fingerprint: str


def _path(root: Path) -> Path:
    return xdg_state_home() / "dsoxlab" / lock_identity(root) / "resume.json"


def invalider(root: Path) -> None:
    """Before any operation that can replace the prepared environment."""
    _path(root).unlink(missing_ok=True)


def _fingerprint(root: Path, lab: LabDefinition, target: str | None) -> Preparation:
    if lab.runtime.type == RuntimeType.SHELL:
        work = (lab.path / lab.runtime.workdir).resolve()
        if not work.is_dir():
            raise RuntimeError(_("resume_missing_workdir"))
        stat = work.stat()
        # Identify the directory, NOT its contents: editing is expected.
        return Preparation(lab.id, None, None, f"{stat.st_dev}:{stat.st_ino}:{work}")

    selected = resoudre_target(lab, target)
    meta = read_repo_metadata(root)
    if meta is None or not meta.infra.provider:
        raise RuntimeError(_("resume_missing_infra"))
    provider = meta.infra.provider
    # Reading workdir() would refresh templates. Use the existing state
    # path instead: no write, no Terraform invocation just for this identity.
    state = xdg_state_home() / "dsoxlab" / meta.id / "terraform" / provider / "terraform.tfstate"
    if not state.is_file():
        raise RuntimeError(_("resume_missing_infra"))
    digest = hashlib.sha256(state.read_bytes()).hexdigest()
    return Preparation(lab.id, selected.name, provider, digest)


def enregistrer(root: Path, lab: LabDefinition, target: str | None) -> None:
    """Call only after successful preparation, under the catalog lock."""
    preparation = _fingerprint(root, lab, target)
    ecrire_atomiquement(
        _path(root), json.dumps(asdict(preparation), ensure_ascii=False) + "\n",
        mode=0o600,
    )


class _MarqueurInvalide(ValueError):
    """Marqueur illisible : jamais montré tel quel, `lire` le traduit."""


def lire(root: Path) -> Preparation:
    try:
        data = json.loads(_path(root).read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise _MarqueurInvalide
        lab, target, provider, fingerprint = (
            data["lab"], data["target"], data["provider"], data["fingerprint"],
        )
        if (
            not isinstance(lab, str) or not lab
            or not isinstance(fingerprint, str) or not fingerprint
            or (target is not None and not isinstance(target, str))
            or (provider is not None and not isinstance(provider, str))
        ):
            raise _MarqueurInvalide
    except (OSError, ValueError, KeyError) as exc:
        raise RuntimeError(_("resume_no_preparation")) from exc
    return Preparation(lab, target, provider, fingerprint)


def verifier(root: Path, lab: LabDefinition, preparation: Preparation) -> None:
    if (
        preparation.lab != lab.id
        or read_context(root).active_lab != lab.id
        or est_nettoye(root, lab.id)
    ):
        raise RuntimeError(_("resume_no_preparation"))
    try:
        current = _fingerprint(root, lab, preparation.target)
    except OSError as exc:
        raise RuntimeError(_("resume_environment_changed")) from exc
    if current.provider != preparation.provider:
        raise RuntimeError(_("resume_provider_changed", provider=preparation.provider or "-"))
    if current != preparation:
        raise RuntimeError(_("resume_environment_changed"))

    if lab.runtime.services:
        if not services.docker_available():
            raise RuntimeError(_("services_docker_absent"))
        meta = read_repo_metadata(root)
        repo_id = meta.id if meta else root.name
        missing = [s.name for s in lab.runtime.services if not services.status(s, repo_id).running]
        if missing:
            raise RuntimeError(_("resume_services_stopped", services=", ".join(missing)))
