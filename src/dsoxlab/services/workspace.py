"""Host-side dashboard coordinator. No lab logic or credentials in the WASM.

The dashboard is a short-lived Zellij session. Explicit actions are handed back
to its Python parent, which invokes the existing interactive CLI on the real
TTY. On return the dashboard is recreated. In particular we never nest Zellij
or silently reset a lab. The private mailbox carries IDs, not shell commands.
"""
from __future__ import annotations

import json
import logging
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Literal
from urllib.parse import urlsplit

from .. import __version__
from ..config import get_lab_home, read_context
from ..discovery.repo import read_repo_metadata
from ..discovery.scanner import discover_labs
from ..i18n import _, langue_a_transmettre
from ..models.lab import LabDefinition
from ..models.runtime import RuntimeType
from ..runtimes.base import SessionSpec
from ..sessions.store import get_recent_results_by_lab
from ..sync import SyncIndisponible, jetons
from . import (
    catalog,
    catalog_status,
    immersive,
    reprise,
    sync_service,
    vue_resultats,
    workspace_admin,
)
from .lab_state import est_nettoye
from .progress_service import pedagogical_sort_key

logger = logging.getLogger(__name__)

SCHEMA = 1
ADMIN_ACTIONS = frozenset({"config_edit", "config_reset", "show_log", "doctor", "support"})
# Actions that can run in a Zellij pane next to the dashboard: no prompt of
# their own that needs the host terminal. The others keep the handoff.
# Every action runs in a Zellij pane when the dashboard lives in Zellij. The legacy
# handoff stays for DSOXLAB_WORKSPACE_PANES=0. `start` and `resume` write their
# layout to a file instead of launching Zellij: the dashboard opens it as a tab.
TAB_ACTIONS = frozenset({"start", "resume"})
# Actions of the Resources window (issue #443): one resource, named "provider:name",
# resolved again by `ressources.commande` at execution.
RESOURCE_ACTIONS = frozenset({"resource_stop", "resource_pause", "resource_start", "resource_destroy"})
ACTIONS = frozenset({"install", "update", "remove", "use", "start", "resume",
                     "clean", "reset", "submit", "guide", "login", "logout", "push", "install_external", "update_all",
                     "provider"}) \
    | ADMIN_ACTIONS | RESOURCE_ACTIONS
PANE_ACTIONS = ACTIONS
# In a pane, a quiet success closes the pane by itself. These ones always wait for
# Enter: the output is what the learner came for (receipt, diagnosis, trace, results).
_LIRE_AVANT_FERMER = frozenset({"push", "submit", "doctor", "support", "show_log", "update", "update_all", "guide"})


class _Panneau:
    """State set by `pane_run` only: the pause and the exit code differ from the handoff."""

    actif = False
    code = 0


def _pause(action: str, failed: bool) -> None:
    _Panneau.code = 1 if failed else 0
    if _Panneau.actif and not failed and action not in _LIRE_AVANT_FERMER:
        return
    input(_("workspace_return"))


def _catalogs() -> tuple[list[dict[str, Any]], dict[str, Path]]:
    installed = catalog.installes()
    roots = {item.id: item.racine.resolve() for item in installed}
    active = catalog.racine_active()
    # A checkout or demo outside the managed directory is browsable, not removable.
    try:
        local = get_lab_home()
    except (RuntimeError, ValueError, OSError):
        local = None
    if local is not None and (local / "meta.yml").is_file() and local.resolve() not in roots.values():
        roots["@local"] = local.resolve()
    if active is not None and active.resolve() not in roots.values():
        roots["@active"] = active.resolve()
    known = catalog.proposes(catalog.lire_manifeste())
    lang = langue_a_transmettre()
    entries: list[dict[str, Any]] = [
        {"id": item.id, "title": item.id, "installed": True, "managed": True,
         # A configured Git remote may embed credentials. Do not copy it to the UI.
         "active": item.actif, "description": "", "repository": ""}
        for item in installed
    ]
    for key in ("@local", "@active"):
        if key in roots:
            entries.append({"id": key, "title": roots[key].name, "installed": True,
                            "managed": False, "active": active is not None and roots[key] == active.resolve(),
                            "description": str(roots[key]), "repository": ""})
    origins = {item.depot for item in installed if item.depot}
    for item in known:
        if item.id not in roots and item.depot not in origins:
            entries.append({"id": item.id, "title": item.id, "installed": False,
                            "managed": True, "active": False,
                            "description": item.description(lang), "repository": item.depot})
    return entries, roots


def _account(root: Path) -> dict[str, str]:
    # Read local token metadata only. Do not refresh, make network calls, or
    # export credentials/identity claims to the renderer.
    try:
        portal = sync_service.configuration(read_repo_metadata(root))
    except SyncIndisponible:
        return {"state": "unavailable", "portal": ""}
    cfg = portal.identite
    session = jetons.lire(cfg.emetteur)
    state = "disconnected"
    if session is not None and session.liee_a(cfg.api, cfg.domaine, cfg.client_id):
        state = "expired" if session.expire else "local_session"
    return {"state": state, "portal": cfg.emetteur, "last_sync": _last_sync(root)}


def _last_sync(root: Path) -> str:
    """One line about the latest send recorded on this machine, or an empty string."""
    from ..services import historique_envois
    from ..services.evidence import identifiant_de_catalogue

    try:
        meta = read_repo_metadata(root)
        last = historique_envois.lire(identifiant_de_catalogue(root, meta.id if meta else None), 1)
    except Exception:  # noqa: BLE001 - a cosmetic line never breaks the snapshot
        return ""
    if not last:
        return ""
    item = last[0]
    # A word in the learner's language, never the raw outcome nor a bare symbol.
    parts = [item["at"][:16].replace("T", " "), _("workspace_last_sync_" + item["outcome"])]
    if item["outcome"] == "written":
        parts.append(f"+{item['added']}")
    return " · ".join(parts)


def _active(root: Path) -> tuple[str | None, str | None]:
    active = read_context(root).active_lab
    if active and est_nettoye(root, active):
        active = None
    try:
        prepared = reprise.lire(root)
    except RuntimeError:
        return active, None
    if est_nettoye(root, prepared.lab):
        return active, None
    # submit clears the context but does not clean the resources. Do not
    # silently prepare another lab on top of that environment.
    return active or prepared.lab, prepared.lab if prepared.lab == active else None


def _result_state(result: dict[str, Any]) -> tuple[str, Any]:
    last = result["last"] or {}
    if result["state"] == "none":
        return "new", None
    if result["state"] not in {"withheld", "measured"}:
        return "unknown", None
    verdict = last.get("verdict")
    state = "passed" if verdict is True else "failed" if verdict is False else None
    if result["state"] == "withheld":
        return state or "unknown", None
    if state is None:
        status = last.get("status")
        state = status if status in {"passed", "failed"} else "unknown"
    return state, result["best"]


def _targets(lab: LabDefinition) -> list[dict[str, Any]]:
    if lab.runtime.type == RuntimeType.SHELL:
        return []
    fr = langue_a_transmettre() == "fr"
    return [{"id": t.name, "label": (t.label_fr if fr else t.label_en) or t.name,
             "hosts": t.hosts()} for t in lab.runtime.targets]


def _lab_item(lab: LabDefinition, rows: list[dict[str, Any]]) -> dict[str, Any]:
    state, best = _result_state(vue_resultats.projection_from_rows(lab, rows))
    return {
        "id": lab.id, "title": lab.title, "section": lab.section or "",
        "level": lab.level, "kind": lab.lab_type, "bloc": lab.bloc or None,
        "skills": list(lab.skills), "difficulty": lab.difficulty or "",
        "duration": lab.estimated_time or "", "state": state, "best": best,
        "guide_allowed": lab.feedback_policy != "verdict",
        # Shown in the details; empty where the guide is restricted (exams).
        "guide_url": lab.doc_url if lab.feedback_policy != "verdict" else "",
        "runtime": lab.runtime.type.value, "targets": _targets(lab),
    }


def _offered(root: Path) -> list[LabDefinition]:
    return sorted(
        (lab for lab in discover_labs(root, lang=langue_a_transmettre()) if lab.is_offered),
        key=pedagogical_sort_key,
    )


def _catalog_items(root: Path) -> list[dict[str, Any]]:
    labs = _offered(root)
    rows = get_recent_results_by_lab(root, [lab.id for lab in labs], limit=vue_resultats.HISTORIQUE_MAX)
    return [_lab_item(lab, rows.get(lab.id, [])) for lab in labs]


def _progress(items: list[dict[str, Any]]) -> dict[str, int]:
    return {
        "total": len(items),
        "attempted": sum(item["state"] != "new" for item in items),
        "passed": sum(item["state"] == "passed" for item in items),
        "failed": sum(item["state"] == "failed" for item in items),
        "unknown": sum(item["state"] == "unknown" for item in items),
    }


def _providers(root: Path) -> tuple[str, list[str]]:
    """The provider in use and the declared candidates, from `meta.yml` (#480).

    The candidates list is empty when the catalog declares one provider, or none:
    there is nothing to choose. The provider is empty while none is resolved.
    """
    try:
        meta = read_repo_metadata(root)
    except Exception:  # noqa: BLE001 — an unreadable meta.yml offers no choice
        return "", []
    if meta is None or meta.infra is None:
        return "", []
    return meta.infra.provider or "", list(meta.infra.providers_available)


def _search_item(catalog_id: str, item: dict[str, Any]) -> dict[str, Any]:
    """Compact cross-catalogue index: no runtime credentials or test details."""
    fields = ("id", "title", "section", "level", "kind", "skills", "difficulty", "state")
    return {"catalog": catalog_id, **{key: item[key] for key in fields}}


def _overview(entries: list[dict[str, Any]], roots: dict[str, Path],
              selected: str, index: list[dict[str, Any]] | None = None) -> list[dict[str, Any]] | None:
    current = None
    for entry in entries:
        entry["progress"] = None
        entry["git"] = None
        # The lab that blocks `update` and `remove` of THIS catalogue: the dashboard
        # acts on the highlighted catalogue, not only on the one it opened.
        entry["active_lab"] = None
        entry["provider"], entry["providers"] = "", []
        root = roots.get(entry["id"])
        if root is None:
            continue
        entry["provider"], entry["providers"] = _providers(root)
        if entry["managed"]:
            entry["git"] = catalog_status.status(root)
        try:
            items = _catalog_items(root)
        except Exception:  # noqa: BLE001 — isolate one unavailable catalogue
            # Do not log exception text or Git URLs: they may contain credentials.
            logger.warning("workspace_catalog_unavailable")
            continue
        entry["progress"] = _progress(items)
        entry["active_lab"] = _active(root)[0]
        if index is not None:
            index.extend(_search_item(entry["id"], item) for item in items)
        if entry["id"] == selected:
            current = items
    return current


def snapshot(selected: str = "") -> dict[str, Any]:
    entries, roots = _catalogs()
    ids = {e["id"] for e in entries}
    if selected not in ids:
        selected = next((e["id"] for e in entries if e["active"]),
                        next(iter(roots), entries[0]["id"] if entries else ""))
    data: dict[str, Any] = {"schema": SCHEMA, "catalogs": entries, "selected": selected,
                           "labs": [], "search_index": [], "active_lab": None, "resume_lab": None,
                           "account": {"state": "unavailable", "portal": ""}, "error": None,
                           "admin": workspace_admin.projection()}
    items = _overview(entries, roots, selected, data["search_index"])
    root = roots.get(selected)
    if root is None:
        return data
    if items is None:
        data["error"] = "catalog_unavailable"
        return data
    try:
        data["active_lab"], data["resume_lab"] = _active(root)
        data["account"] = _account(root)
        data["labs"] = items
    except Exception:  # noqa: BLE001 — isolate a broken catalog; do not claim zero progress
        data["labs"] = []
        data["error"] = "catalog_unavailable"
    return data


def _catalog_command(action: str, selected: str, entry: dict[str, Any],
                     active: str | None) -> list[str]:
    if not entry["managed"]:
        raise ValueError(_("workspace_unmanaged"))
    if action in {"update", "remove"} and active:
        raise ValueError(_("workspace_finish_first"))
    return ["catalog", action, selected]


def _lab_command(action: str, root: Path, lab_id: str,
                 active: str | None, resumable: str | None, target: str) -> list[str]:
    labs = {lab.id: lab for lab in _offered(root)}
    if lab_id not in labs or lab_id.startswith("-") or any(ord(c) < 32 for c in lab_id):
        raise ValueError(_("workspace_lab_missing"))
    options = ["--lab-home", str(root)]
    if action == "start":
        # Only a lab that can be resumed is refused. An active lab whose environment
        # is gone (a VM destroyed from Resources) starts again, as `dsoxlab start`
        # does in a terminal: refusing it left the workspace with no way out (#459).
        if active == lab_id and resumable == lab_id:
            raise ValueError(_("workspace_resume_first"))
        return ["start", lab_id, "--immersive", *_target_options(labs[lab_id], target), *options]
    if action == "resume":
        if lab_id != resumable:
            raise ValueError(_("workspace_no_preparation"))
        return ["resume", lab_id, "--immersive", *options]
    if action == "clean":
        return _clean_command(root, labs[lab_id], active, resumable)
    if action == "submit":
        # The lab the workspace prepared, as for clean (#477). submit asks nothing:
        # the dashboard's confirmation is the only one.
        command = _clean_command(root, labs[lab_id], active, resumable)
        return ["submit", *command[1:]]
    if action == "reset":
        # Same condition as clean: only the lab the workspace prepared (#476). The
        # dashboard already asked, with its warning: no second prompt in the pane.
        return ["reset", *_clean_command(root, labs[lab_id], active, resumable)[1:], "--yes"]
    if action == "guide":
        if labs[lab_id].feedback_policy == "verdict":
            raise ValueError(_("workspace_guide_restricted"))
        return ["guide", lab_id, "--open", *options]
    raise ValueError(_("workspace_bad_action"))


def _target_options(lab: LabDefinition, target: str) -> list[str]:
    if lab.runtime.type == RuntimeType.SHELL and not target:
        return []
    if not target or target.startswith("-") or target not in {t.name for t in lab.runtime.targets}:
        raise ValueError(_("workspace_target_required"))
    if lab.runtime.type == RuntimeType.SHELL:
        raise ValueError(_("workspace_target_required"))
    return ["--target", target]


def _clean_command(root: Path, lab: LabDefinition, active: str | None,
                   resumable: str | None) -> list[str]:
    if lab.id != active or resumable != lab.id:
        raise ValueError(_("workspace_cli_recover"))
    preparation = reprise.lire(root)
    reprise.verifier(root, lab, preparation)
    target = ["--target", preparation.target] if preparation.target else []
    return ["clean", lab.id, *target, "--lab-home", str(root)]


def _account_command(action: str, root: Path) -> list[str]:
    account = _account(root)["state"]
    if account == "unavailable":
        raise ValueError(_("workspace_no_portal"))
    if action != "login" and account not in {"local_session", "expired"}:
        raise ValueError(_("workspace_login_first"))
    return [action, "--lab-home", str(root)]


def _special_command(action: str, selected: str, lab_id: str, target: str) -> list[str]:
    sentinel, command = ("@external", "add") if action == "install_external" else ("@all", "update")
    if selected != sentinel or lab_id or target:
        raise ValueError(_("workspace_bad_action"))
    return ["catalog", command]


def _admin_command(action: str, selected: str, item: str, value: str = "") -> list[str]:
    if selected != "@admin":
        raise ValueError(_("workspace_bad_action"))
    if action == "show_log":
        # Do not expose raw diagnostic output through an active exam. If
        # an environment cannot be identified, require recovery via CLI.
        for root in _catalogs()[1].values():
            active, _resume = _active(root)
            if active and not any(lab.id == active and lab.feedback_policy != "verdict" for lab in _offered(root)):
                raise ValueError(_("workspace_guide_restricted"))
    argv = workspace_admin.command(action, item, value)
    if argv is None:
        raise ValueError(_("workspace_bad_action"))
    return argv


def _provider_command(root: Path, target: str) -> list[str]:
    """Only one of the providers the catalog declares (#480); `use --provider` decides the rest."""
    if not target or target not in _providers(root)[1]:
        raise ValueError(_("workspace_bad_action"))
    return ["use", "--provider", target, "--lab-home", str(root)]


def _resource_command(action: str, selected: str, item: str) -> list[str]:
    if selected != "@resources":
        raise ValueError(_("workspace_bad_action"))
    from . import ressources

    return ressources.commande(action, item)


def command_for(action: str, selected: str, lab_id: str = "", target: str = "") -> list[str]:
    """Resolve IDs again at handoff; reject stale selections and unsafe actions."""
    # The target is a machine for `start`, a chosen value for `config_edit` (#481),
    # and a provider for `provider` (#480).
    if action not in ACTIONS or (target and action not in {"start", "config_edit", "provider"}):
        raise ValueError(_("workspace_bad_action"))
    if action in ADMIN_ACTIONS:
        return _admin_command(action, selected, lab_id, target)
    if action in RESOURCE_ACTIONS:
        return _resource_command(action, selected, lab_id)
    if action in {"install_external", "update_all"}:
        return _special_command(action, selected, lab_id, target)
    entries, roots = _catalogs()
    entry = next((item for item in entries if item["id"] == selected), None)
    if entry is None or selected.startswith("-"):
        raise ValueError(_("workspace_catalog_missing"))
    if action == "install":
        if entry["installed"]:
            raise ValueError(_("workspace_installed"))
        return ["catalog", "add", selected]
    root = roots.get(selected)
    if root is None:
        raise ValueError(_("workspace_install_first"))
    if action == "provider":
        return _provider_command(root, target)
    active, resumable = _active(root)
    if action in {"update", "remove", "use"}:
        return _catalog_command(action, selected, entry, active)
    if action in {"login", "logout", "push"}:
        return _account_command(action, root)
    return _lab_command(action, root, lab_id, active, resumable, target)


def pane_command(action: str, selected: str, lab_id: str = "", target: str = "") -> dict[str, Any]:
    """Re-validate an action, then return the argv a Zellij pane will run.

    `start` and `resume` run the CLI itself and hand the layout back in a file.
    Every other action runs `pane_run`, which reuses the same executors as the
    handoff (prompts, safety checks, receipts) inside the pane's own terminal.
    """
    if action not in PANE_ACTIONS:
        raise ValueError(_("workspace_bad_action"))
    argv = command_for(action, selected, lab_id, target)  # refuse early, before any pane
    env = f"os.environ['DSOXLAB_LANG']={langue_a_transmettre()!r}; "
    if action == "reset":
        # Reset, then resume in the same pane: the resume hands its layout back, and
        # the dashboard reopens the lab tab on the lab just reset (#476).
        layout_file = str(Path(tempfile.mkdtemp(prefix="dsoxlab-tab-")) / "layout.kdl")
        env += f"os.environ['DSOXLAB_IMMERSIVE_LAYOUT_FILE']={layout_file!r}; "
        code = f"import os, sys; {env}from dsoxlab.services.workspace import pane_reset; pane_reset(*sys.argv[1:])"
        return {"schema": 1, "accepted": True, "title": f"reset {lab_id}",
                "layout_file": layout_file, "argv": [sys.executable, "-c", code, selected, lab_id, target]}
    if action not in TAB_ACTIONS:
        code = f"import os, sys; {env}from dsoxlab.services.workspace import pane_run; pane_run(*sys.argv[1:])"
        return {"schema": 1, "accepted": True, "title": f"{action} {lab_id or selected}".strip(),
                "layout_file": "", "argv": [sys.executable, "-c", code, action, selected, lab_id, target]}
    layout_file = str(Path(tempfile.mkdtemp(prefix="dsoxlab-tab-")) / "layout.kdl")
    env += f"os.environ['DSOXLAB_IMMERSIVE_LAYOUT_FILE']={layout_file!r}; "
    code = f"import os; {env}from dsoxlab.cli import main; main()"
    return {"schema": 1, "accepted": True, "title": " ".join(argv[:2]),
            "layout_file": layout_file, "argv": [sys.executable, "-c", code, *argv]}


def pane_run(action: str, selected: str, lab_id: str = "", target: str = "") -> None:
    """Run one dashboard action inside a pane, then exit with its real code."""
    _Panneau.actif = True
    env = {**os.environ}
    try:
        argv = command_for(action, selected, lab_id, target)
        if action == "clean":
            # The dashboard already asked, with the warning: a second prompt whose
            # default is "no" made a plain Enter abort the clean without a word.
            argv.append("--yes")
        _execute(action, argv, env)
    except (ValueError, RuntimeError, OSError) as exc:
        print(_("workspace_refused", detail=str(exc)))
        input(_("workspace_return"))
        raise SystemExit(1) from None
    raise SystemExit(_Panneau.code)


def pane_reset(selected: str, lab_id: str, target: str = "") -> None:
    """Reset the lab, then resume it: its layout file reopens the lab tab (#476).

    A failed reset stops there and stays on screen; nothing is resumed on a lab
    whose reset did not finish.
    """
    _Panneau.actif = True
    cli = [sys.executable, "-c", "from dsoxlab.cli import main; main()"]
    try:
        argv = command_for("reset", selected, lab_id, target)
    except (ValueError, RuntimeError, OSError) as exc:
        print(_("workspace_refused", detail=str(exc)))
        input(_("workspace_return"))
        raise SystemExit(1) from None
    result = subprocess.run([*cli, *argv], env={**os.environ}, check=False)
    if result.returncode:
        _pause("reset", True)
        raise SystemExit(result.returncode)
    try:
        resume = command_for("resume", selected, lab_id)
    except ValueError as exc:
        print(_("workspace_refused", detail=str(exc)))
        input(_("workspace_return"))
        raise SystemExit(1) from None
    raise SystemExit(subprocess.run([*cli, *resume], env={**os.environ}, check=False).returncode)


def _pane_answer(action: str, selected: str, lab_id: str, target: str) -> dict[str, Any]:
    try:
        return pane_command(action, selected, lab_id, target)
    except ValueError as exc:
        return {"schema": 1, "accepted": False, "reason": str(exc)}


def refresh_interval() -> int:
    if workspace_admin.preference_module() is not None:
        return int(workspace_admin.setting("interface.refresh_interval_seconds", 60))
    raw = os.environ.get("DSOXLAB_REFRESH_INTERVAL", "60")
    if raw.isascii() and raw.isdecimal() and len(raw) <= 4:
        value = int(raw)
        if 0 <= value <= 3600:
            return value
    return 60


def _layout(
    plugin: Path, mailbox: Path, selected: str, notice: str,
    *, view: str = "catalogs", focus_lab: str = "",
) -> str:
    notice = "".join(c if ord(c) >= 32 and ord(c) != 127 else " " for c in notice)[:400]
    fields = {"role": "dashboard", "python": sys.executable, "root": str(Path.cwd()),
              "mailbox": str(mailbox), "selected": selected, "notice": notice,
              "view": view, "focus_lab": focus_lab,
              "refresh_interval": str(refresh_interval()),
              "panes": "false" if os.environ.get("DSOXLAB_WORKSPACE_PANES") == "0" else "true",
              "pane_mode": "tiled" if os.environ.get("DSOXLAB_PANE_MODE") == "tiled" else "floating",
              "lang": langue_a_transmettre(),
              # Le même thème que celui des onglets de lab : sans lui, le tableau de bord
              # restait sombre quand le lecteur suivait le thème choisi.
              "theme": immersive.theme_actif(),
              # Le bouton « ? Aide » rouvre ce même plugin en pane flottant, rôle `help`.
              "self_url": "file:" + str(plugin),
              # La version en cours, affichée à gauche du bouton d'aide.
              "version": __version__}
    config = "".join(f"        {key} {immersive._quote(value)}\n" for key, value in fields.items())
    return ("layout {\n    pane borderless=true focus=true {\n"
            f"        plugin location={immersive._quote('file:' + str(plugin))} {{\n"
            + config + "        }\n    }\n}\n")


def _request(path: Path, action: str, selected: str, lab: str, target: str = "") -> None:
    # Parent creates the private directory; exclusive creation prevents replacing
    # a request or following a symlink. Never accept arbitrary argv.
    if action not in ACTIONS or not selected or any(len(v) > 1024 or any(ord(c) < 32 or ord(c) == 127 for c in v)
                                    for v in (selected, lab, target)):
        raise ValueError(_("workspace_bad_request"))
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as out:
        json.dump({"action": action, "selected": selected, "lab": lab, "target": target}, out)


def _read_request(mailbox: Path) -> tuple[str, str, str, str]:
    request = json.loads(mailbox.read_text(encoding="utf-8"))
    action, selected, lab, target = (request[key] for key in ("action", "selected", "lab", "target"))
    if not all(isinstance(value, str) for value in (action, selected, lab, target)):
        raise ValueError(_("workspace_bad_request"))
    return action, selected, lab, target


#: Le nom de la session Zellij de l'espace de formation : un par compte, puisque
#: Zellij range ses sessions par utilisateur. Fixe, pour être retrouvé (#468).
SESSION_ESPACE = "dsoxlab"


def etat_de_la_session(liste: str, nom: str) -> Literal["vivante", "morte", "absente"]:
    """L'état de la session ``nom`` dans la sortie de ``zellij list-sessions -n``.

    Une ligne commence par le nom, puis ``[Created …]`` ; une session morte que
    Zellij peut ressusciter porte ``EXITED``. Le nom se compare en entier :
    ``dsoxlab-ancien`` n'est pas ``dsoxlab``.
    """
    for ligne in liste.splitlines():
        champs = ligne.split()
        if champs and champs[0] == nom:
            return "morte" if "EXITED" in ligne else "vivante"
    return "absente"


def _etat_de_l_espace(executable: str, env: dict[str, str]) -> Literal["vivante", "morte", "absente"]:
    """Interroge Zellij. Une liste illisible vaut « absente » : on crée, sans rien détruire."""
    try:
        sortie = subprocess.run([executable, "list-sessions", "-n"], env=env, check=False,
                                capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return "absente"
    return etat_de_la_session(sortie.stdout or "", SESSION_ESPACE)


def _dashboard_session(executable: str, plugin: Path, env: dict[str, str],
                       selected: str, notice: str, view: str,
                       focus_lab: str) -> tuple[str, str, str, str] | None:
    # Reprendre plutôt qu'ouvrir une seconde session (#468) : fermer le terminal
    # laisse la session en arrière-plan, avec l'onglet du lab en cours. En
    # rouvrir une autre cachait cet onglet et accumulait les sessions.
    from ..reporting import info

    etat = _etat_de_l_espace(executable, env)
    if etat == "vivante":
        info(_("tui_reprise"))
        result = subprocess.run([executable, "attach", SESSION_ESPACE], env=env, check=False)
        if result.returncode:
            raise RuntimeError(_("immersive_failed", code=result.returncode))
        # La boîte aux lettres est celle de la session reprise, pas la nôtre :
        # en mode panneaux, les actions n'y passent pas.
        return None
    if etat == "morte":
        # Jamais réutilisée en silence : on le dit, puis on la remplace.
        info(_("tui_session_remplacee"))
        subprocess.run([executable, "delete-session", SESSION_ESPACE], env=env, check=False)
    with tempfile.TemporaryDirectory(prefix="dsoxlab-dashboard-") as directory:
        home = Path(directory)
        mailbox = home / "request.json"
        layout, config = home / "layout.kdl", home / "config.kdl"
        layout.write_text(_layout(plugin, mailbox, selected, notice, view=view, focus_lab=focus_lab), encoding="utf-8")
        cfg = immersive.construire_config(SessionSpec(command=[sys.executable]), Path.cwd(), espace=True)
        config.write_text(cfg, encoding="utf-8")
        result = subprocess.run(
            immersive.commande_zellij_espace(executable, home, config, layout, SESSION_ESPACE),
            env=env, check=False)
        if result.returncode:
            raise RuntimeError(_("immersive_failed", code=result.returncode))
        return _read_request(mailbox) if mailbox.is_file() else None


def external_reference(raw: str) -> str:
    """Only explicit HTTPS Git URLs without inline credentials or parameters."""
    if len(raw) > 1024 or any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in raw):
        raise ValueError(_("workspace_external_invalid"))
    url = urlsplit(raw)
    if (url.scheme != "https" or not url.hostname or url.username is not None
            or url.password is not None or not url.path.strip("/")
            or url.query or url.fragment or "\\" in raw or "@" in url.netloc):
        raise ValueError(_("workspace_external_invalid"))
    # Accessing port validates its syntax/range.
    port = url.port
    if port == 0:
        raise ValueError(_("workspace_external_invalid"))
    return raw


def _ask_external() -> str | None:
    raw = input(_("workspace_external_url")).strip()
    if not raw:
        return None
    reference = external_reference(raw)
    print(_("workspace_external_trust"))
    answer = input(_("workspace_external_confirm"))
    return reference if answer.strip().lower() in {"yes", "oui"} else None


def _lab_ids(root: Path) -> set[str] | None:
    try:
        return {lab.id for lab in _offered(root)}
    except Exception:  # noqa: BLE001 — no count is better than a false count
        logger.warning("Cannot compare catalogue lab inventories")
        return None


def _update_catalogue(argv: list[str], env: dict[str, str]) -> tuple[bool, str]:
    selected = argv[-1]
    # Repeat the safety checks immediately before the interactive handoff.
    command_for("update", selected)
    roots = _catalogs()[1]
    root = roots[selected]
    before = _lab_ids(root)
    cli = [sys.executable, "-c", "from dsoxlab.cli import main; main()"]
    result = subprocess.run([*cli, *argv], env=env, check=False, text=True)
    if result.returncode:
        return False, _("workspace_exit", action="update", code=result.returncode)
    after = _lab_ids(root)
    if before is None or after is None:
        return True, _("workspace_update_unmeasured")
    return True, _("workspace_update_counts", added=len(after - before),
                    removed=len(before - after), total=len(after))


def _update_all(env: dict[str, str]) -> str:
    """Apply the same single-catalogue guard to each installed checkout."""
    updated = skipped = failed = 0
    for item in catalog.installes():
        try:
            if _active(item.racine)[0]:
                skipped += 1
                print(f"{item.id}: " + _("workspace_finish_first"))
                continue
            ok, notice = _update_catalogue(["catalog", "update", item.id], env)
        except (ValueError, RuntimeError, OSError):
            failed += 1
            print(f"{item.id}: " + _("workspace_update_failed"))
            continue
        print(f"{item.id}: {notice}")
        if ok:
            updated += 1
        else:
            failed += 1
    return _("workspace_update_all_counts", updated=updated, skipped=skipped, failed=failed)


def _execute_admin(action: str, argv: list[str], env: dict[str, str]) -> str:
    if action == "config_edit" and "--" not in argv:
        raw = input(_("workspace_setting_value", setting=argv[-1])).strip()
        if not raw:
            return _("workspace_cancelled")
        # No shell; use the typed CLI validator. '--' stops option parsing.
        argv = [*argv[:2], "--", argv[-1], raw]
    cli = [sys.executable, "-c", "from dsoxlab.cli import main; main()"]
    result = subprocess.run([*cli, *argv], env=env, check=False, text=True)
    _pause(action, bool(result.returncode))
    return _("workspace_exit", action=action, code=result.returncode)


def _execute_resource(action: str, argv: list[str], env: dict[str, str]) -> str:
    """A container is driven by docker itself; a machine by the dsoxlab CLI of its catalog."""
    if argv[0] != "docker":
        argv = [sys.executable, "-c", "from dsoxlab.cli import main; main()", *argv]
    result = subprocess.run(argv, env=env, check=False, text=True)
    _pause(action, bool(result.returncode))
    return _("workspace_exit", action=action, code=result.returncode)


def _execute(action: str, argv: list[str], env: dict[str, str]) -> str:
    if action in ADMIN_ACTIONS:
        return _execute_admin(action, argv, env)
    if action in RESOURCE_ACTIONS:
        return _execute_resource(action, argv, env)
    if action in {"update", "update_all"}:
        ok, notice = (True, _update_all(env)) if action == "update_all" else _update_catalogue(argv, env)
        print(notice)
        _pause(action, not ok)
        return notice
    if action == "install_external":
        reference = _ask_external()
        if reference is None:
            return _("workspace_cancelled")
        argv = [*argv, reference]
    if action == "remove":
        answer = input(_("workspace_confirm_remove"))
        if answer.strip().lower() not in {"yes", "oui"}:
            return _("workspace_cancelled")
    cli = [sys.executable, "-c", "from dsoxlab.cli import main; main()"]
    if action == "push":
        result = subprocess.run([*cli, *argv, "--json"], env=env, check=False,
                                stdout=subprocess.PIPE, text=True)
        notice = push_notice(result.returncode, result.stdout)
        print(notice)
    else:
        result = subprocess.run([*cli, *argv], env=env, check=False, text=True)
        notice = _("workspace_exit", action=action, code=result.returncode)
    if result.returncode or action not in {"start", "resume"}:
        _pause(action, bool(result.returncode))
    return notice


def _trace_ids() -> set[str]:
    traces = workspace_admin.projection()["traces"]
    return {entry["id"] for entry in traces} if traces is not None else set()


def _execute_lab(action: str, argv: list[str], env: dict[str, str]) -> tuple[str, bool]:
    """Return a real failure flag; never infer it by parsing translated output."""
    before = _trace_ids()
    cli = [sys.executable, "-c", "from dsoxlab.cli import main; main()"]
    result = subprocess.run([*cli, *argv], env=env, check=False, text=True)
    if result.returncode:
        input(_("workspace_return"))
    # Exit 130 is an interruption, not a setup failure. A new trace is a clue,
    # not proof of the exact cause (another process could have written it).
    diagnostics = result.returncode not in {0, 130} and bool(_trace_ids() - before)
    return _("workspace_exit", action=action, code=result.returncode), diagnostics


def _next_view(action: str, lab: str, view: str, focus: str) -> tuple[str, str]:
    if action in ADMIN_ACTIONS:
        return ("logs" if action in {"show_log", "doctor", "support"} else "settings"), focus
    if action in {"start", "resume", "clean", "reset", "submit", "guide"}:
        return "labs", lab
    if action in {"install", "install_external", "update", "update_all", "remove", "use"}:
        return "catalogs", ""
    return view, focus


def _handle_request(
    request: tuple[str, str, str, str], env: dict[str, str],
    previous_selected: str, view: str, focus_lab: str,
) -> tuple[str, str, str, str]:
    action, selected, lab, target = request
    view, focus_lab = _next_view(action, lab, view, focus_lab)
    try:
        argv = command_for(action, selected, lab, target)
        if action in {"start", "resume"}:
            notice, diagnostics = _execute_lab(action, argv, env)
            if diagnostics:
                view = "logs"
        else:
            notice = _execute(action, argv, env)
        if action in {"install_external", "update_all"}:
            selected = ""
    except (ValueError, RuntimeError, OSError) as exc:
        notice = _("workspace_refused", detail=str(exc))
    if action in ADMIN_ACTIONS:
        selected = previous_selected
    return selected, notice, view, focus_lab


def _rejoindre_depuis_zellij() -> None:
    """Lancé dans une session Zellij : rejoindre l'espace au lieu de refuser (#475).

    Dans la session de l'espace, on revient au tableau de bord (premier onglet). Dans une
    autre session, on bascule sur l'espace s'il est ouvert. Sans espace ouvert, ou si la
    bascule échoue (Zellij antérieur à 0.44), le refus dit quoi faire.
    """
    from ..reporting import info

    executable = shutil.which("zellij")
    if executable is None:
        raise RuntimeError(_("tui_missing"))
    env = dict(os.environ)
    if env.get("ZELLIJ_SESSION_NAME") == SESSION_ESPACE:
        subprocess.run([executable, "action", "go-to-tab", "1"], env=env, check=False)
        info(_("tui_deja_dans_l_espace"))
        return
    if _etat_de_l_espace(executable, env) != "vivante":
        raise RuntimeError(_("tui_nested_sans_espace"))
    bascule = subprocess.run([executable, "action", "switch-session", SESSION_ESPACE],
                             env=env, check=False)
    if bascule.returncode:
        raise RuntimeError(_("tui_nested"))


def ouvrir() -> None:
    if os.environ.get("ZELLIJ") and not os.environ.get(immersive.VARIABLE_FICHIER_DISPOSITION):
        _rejoindre_depuis_zellij()
        return
    executable = immersive.verifier(espace=True)
    plugin = immersive.plugin_experimental()
    if plugin is None:
        raise RuntimeError(_("workspace_plugin_required"))
    selected, notice = "", ""
    view, focus_lab = "catalogs", ""
    env = {**os.environ, "DSOXLAB_LANG": langue_a_transmettre()}
    env.pop("DSOXLAB_LAB_SESSION", None)
    env.pop("DSOXLAB_TARGET", None)
    while True:
        try:
            request = _dashboard_session(executable, plugin, env, selected, notice, view, focus_lab)
        except (ValueError, KeyError, TypeError):
            selected, notice = "", _("workspace_bad_request")
            continue
        if request is None:
            return
        selected, notice, view, focus_lab = _handle_request(request, env, selected, view, focus_lab)


def _receipt(stdout: str) -> tuple[bool, int, int, int, int]:
    receipt = json.loads(stdout)
    if receipt["schema"] != 1 or receipt["dry_run"] is not False:
        raise ValueError(_("workspace_bad_receipt"))
    added, duplicates, total = (receipt[key] for key in ("added", "duplicates", "total"))
    excluded = receipt["excluded"]
    if any(type(n) is not int or n < 0 for n in (added, duplicates, total, *excluded.values())):
        raise ValueError(_("workspace_bad_receipt"))
    if type(receipt["written"]) is not bool:
        raise ValueError(_("workspace_bad_receipt"))
    return receipt["written"], added, duplicates, sum(excluded.values()), total


def push_notice(code: int, stdout: str) -> str:
    if code != 0:
        return _("workspace_push_failed", code=code)
    try:
        written, added, duplicates, excluded, total = _receipt(stdout)
    except (ValueError, KeyError, TypeError, AttributeError):
        return _("workspace_bad_receipt")
    return _("workspace_push_written" if written else "workspace_push_current",
             added=added, duplicates=duplicates, excluded=excluded, total=total)


def _check_updates(selected: str) -> dict[str, Any]:
    """Explicit fetch, then rebuild the entire local projection."""
    entries, roots = _catalogs()
    entry = next((e for e in entries if e["id"] == selected), None)
    root = roots.get(selected)
    checked = bool(entry and entry["managed"] and root is not None and catalog_status.fetch(root))
    data = snapshot(selected)
    data["remote_checked"] = checked
    return data


def _periodic_snapshot(selected: str) -> dict[str, Any]:
    """Local refresh by default. Optional remote check of selected catalogue only."""
    enabled = os.environ.get("DSOXLAB_CATALOG_CHECK_UPDATES", "").strip().lower() in {
        "1", "true", "yes", "on", "oui",
    }
    if not workspace_admin.setting("catalogs.check_updates", enabled):
        return snapshot(selected)
    raw = os.environ.get("DSOXLAB_CATALOG_CHECK_INTERVAL", "24")
    hours = int(raw) if raw.isascii() and raw.isdecimal() and len(raw) <= 3 else 24
    hours = int(workspace_admin.setting("catalogs.check_interval_hours", hours if 1 <= hours <= 168 else 24))
    entries, roots = _catalogs()
    entry = next((e for e in entries if e["id"] == selected), None)
    root = roots.get(selected)
    if entry and entry["managed"] and root is not None and catalog_status.due(root, hours):
        return _check_updates(selected)
    return snapshot(selected)


def _resources() -> dict[str, Any]:
    """La fenêtre Ressources : l'inventaire, et son document déjà traduit (#443).

    Le rendu se fait ici et pas dans le plugin : la règle « une sonde muette
    se dit non mesurée » et les libellés vivent à un seul endroit, testé en
    Python, et le plugin n'affiche que du Markdown.
    """
    from . import ressources

    inventaire = ressources.inventorier()
    return {**inventaire.en_json(), "markdown": ressources.en_markdown(inventaire)}


#: The variable a lab terminal carries (`shell.py`, `vm.py`): it names the lab.
_VARIABLE_DU_LAB = b"DSOXLAB_LAB_SESSION="
_SHELLS = frozenset({"bash", "zsh", "sh", "dash", "fish", "ksh"})


def _stat(entree: Path) -> tuple[str, int, int, int] | None:
    """(comm, ppid, pgrp, tpgid) of a process, or None when it cannot be read."""
    try:
        texte = (entree / "stat").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    # The command name is between parentheses and may hold spaces: split after the last one.
    debut, fin = texte.find("("), texte.rfind(")")
    champs = texte[fin + 2:].split()
    if debut < 0 or fin < 0 or len(champs) < 6:
        return None
    return texte[debut + 1:fin], int(champs[1]), int(champs[2]), int(champs[5])


def _lab_du_processus(entree: Path) -> str | None:
    try:
        environ = (entree / "environ").read_bytes()
    except OSError:
        return None
    for variable in environ.split(b"\0"):
        if variable.startswith(_VARIABLE_DU_LAB):
            return variable[len(_VARIABLE_DU_LAB):].decode("utf-8", "replace") or None
    return None


def programmes_en_cours(proc: Path | None = None) -> list[dict[str, str]]:
    """The programs a learner runs in the foreground of a lab terminal (#479).

    A program counts when it leads the terminal's foreground group and its parent
    is a shell of a lab terminal: an editor, a pager, a `sleep` left running. A
    shell at its prompt is itself the foreground, and its parent is not a shell.
    A background job is not the foreground. On a VM lab, what runs on the remote
    machine is not visible from here: only the local `ssh` is.
    """
    racine = proc or Path("/proc")
    infos: dict[int, tuple[str, int, int, int, str | None]] = {}
    for entree in racine.iterdir() if racine.is_dir() else ():
        if not entree.name.isdecimal():
            continue
        stat = _stat(entree)
        if stat is not None:
            infos[int(entree.name)] = (*stat, _lab_du_processus(entree))
    trouves: list[dict[str, str]] = []
    for pid, (comm, ppid, pgrp, tpgid, lab) in sorted(infos.items()):
        parent = infos.get(ppid)
        if lab is None or pgrp != tpgid or pid != pgrp or parent is None:
            continue
        if parent[0] in _SHELLS and parent[4] is not None:
            trouves.append({"program": comm, "lab": lab})
    return trouves


def _bridge_answers(args: list[str]) -> dict[str, Any] | None:
    """The JSON a bridge call prints, or None when the arguments match nothing."""
    name, rest = (args[0], args[1:]) if args else ("", [])
    sizes = {"snapshot": 1, "periodic": 1, "check-updates": 1, "pane": 4, "request": 5,
             "resources": 0, "busy": 0}
    if sizes.get(name) != len(rest):
        return None
    if name == "resources":
        return _resources()
    if name == "busy":
        return {"schema": 1, "busy": programmes_en_cours()}
    if name == "snapshot":
        return snapshot(rest[0])
    if name == "periodic":
        return _periodic_snapshot(rest[0])
    if name == "check-updates":
        return _check_updates(rest[0])
    if name == "pane":
        return _pane_answer(*rest)
    _request(Path(rest[0]), *rest[1:])
    return {"schema": 1, "accepted": True}


def main() -> None:
    # Private host bridge called by WASM using separated arguments. No secrets
    # or untrusted stdout/stderr are sent to the renderer.
    answer = _bridge_answers(sys.argv[1:])
    if answer is None:
        raise SystemExit(2)
    print(json.dumps(answer, ensure_ascii=False))


if __name__ == "__main__":
    main()
