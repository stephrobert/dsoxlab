"""Host-side dashboard coordinator. No lab logic or credentials in the WASM.

The dashboard is a short-lived Zellij session. Explicit actions are handed back
to its Python parent, which invokes the existing interactive CLI on the real
TTY. On return the dashboard is recreated. In particular we never nest Zellij
or silently reset a lab. The private mailbox carries IDs, not shell commands.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from ..config import get_lab_home, read_context
from ..discovery.repo import read_repo_metadata
from ..discovery.scanner import discover_labs
from ..i18n import langue_a_transmettre
from ..runtimes.base import SessionSpec
from ..sessions.store import get_best_scores
from ..sync import SyncIndisponible, jetons
from . import catalog, immersive, reprise, sync_service, vue_resultats
from .lab_state import est_nettoye

SCHEMA = 1
ACTIONS = frozenset({"install", "update", "remove", "use", "start", "resume",
                     "clean", "guide", "login", "logout", "push"})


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
    return {"state": state, "portal": cfg.emetteur}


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


def snapshot(selected: str = "") -> dict[str, Any]:
    entries, roots = _catalogs()
    ids = {e["id"] for e in entries}
    if selected not in ids:
        selected = next((e["id"] for e in entries if e["active"]),
                        next(iter(roots), entries[0]["id"] if entries else ""))
    data: dict[str, Any] = {"schema": SCHEMA, "catalogs": entries, "selected": selected,
                           "labs": [], "active_lab": None, "resume_lab": None,
                           "account": {"state": "unavailable", "portal": ""}, "error": None}
    root = roots.get(selected)
    if root is None:
        return data
    try:
        labs = sorted(
            (lab for lab in discover_labs(root, lang=langue_a_transmettre()) if lab.is_offered),
            key=lambda lab: (lab.bloc, lab.bloc_order, lab.id),
        )
        scores = get_best_scores(root, [lab.id for lab in labs]) if labs else {}
        data["active_lab"], data["resume_lab"] = _active(root)
        data["account"] = _account(root)
        for lab in labs:
            # Reuse the engine's filtered projection. Exam verdict is the LAST
            # attempt only, not a reconstruction from marks or blocking tests.
            state, best = "new", None
            if lab.id in scores:
                result = vue_resultats.projection(root, lab)
                last = result["last"] or {}
                if result["state"] == "withheld":
                    verdict = last.get("verdict")
                    state = "passed" if verdict is True else "failed" if verdict is False else "unknown"
                elif result["state"] == "measured":
                    verdict = last.get("verdict")
                    status = last.get("status")
                    state = ("passed" if verdict is True else "failed" if verdict is False else
                             "passed" if status == "passed" else "failed" if status == "failed" else "unknown")
                    best = result["best"]
                elif result["state"] != "none":
                    state = "unknown"
            data["labs"].append({
                "id": lab.id, "title": lab.title, "section": lab.section or "",
                "level": lab.level, "kind": lab.lab_type, "bloc": lab.bloc or None,
                "skills": list(lab.skills), "difficulty": lab.difficulty or "",
                "duration": lab.estimated_time or "", "state": state, "best": best,
                "guide_allowed": lab.feedback_policy != "verdict",
            })
    except Exception:  # noqa: BLE001 — isolate a broken catalog; do not claim zero progress
        data["labs"] = []
        data["error"] = "catalog_unavailable"
    return data


def command_for(action: str, selected: str, lab_id: str = "") -> list[str]:
    """Resolve IDs again at handoff; reject stale selections and unsafe actions."""
    if action not in ACTIONS:
        raise ValueError("Unknown workspace action")
    entries, roots = _catalogs()
    entry = next((item for item in entries if item["id"] == selected), None)
    if entry is None:
        raise ValueError("Catalog no longer available")
    if action == "install":
        if entry["installed"]:
            raise ValueError("Catalog already installed")
        return ["catalog", "add", selected]
    root = roots.get(selected)
    if root is None:
        raise ValueError("Install the catalog first")
    options = ["--lab-home", str(root)]
    active, resumable = _active(root)
    if action in {"update", "remove", "use"}:
        if not entry["managed"]:
            raise ValueError("Unmanaged catalog")
        if action in {"update", "remove"} and active:
            raise ValueError("Clean or finish the active lab first")
        return ["catalog", action, selected]
    if action in {"login", "logout", "push"}:
        if _account(root)["state"] == "unavailable":
            raise ValueError("Catalog has no supported portal")
        return [action, *options]
    labs = {lab.id: lab for lab in discover_labs(root, lang=langue_a_transmettre()) if lab.is_offered}
    if lab_id not in labs or lab_id.startswith("-") or any(ord(c) < 32 for c in lab_id):
        raise ValueError("Lab no longer available")
    if action == "start":
        if active:
            raise ValueError("Resume or explicitly clean the active lab first")
        return ["start", lab_id, "--immersive", *options]
    if action == "resume":
        if lab_id != resumable:
            raise ValueError("No matching preparation")
        return ["resume", lab_id, "--immersive", *options]
    if action == "clean":
        if lab_id != active or resumable != lab_id:
            raise ValueError("Use the CLI to recover the active environment")
        preparation = reprise.lire(root)
        # Never clean a different provider or a replacement environment.
        reprise.verifier(root, labs[lab_id], preparation)
        target = ["--target", preparation.target] if preparation.target else []
        return ["clean", lab_id, *target, *options]
    if action == "guide":
        # Conservative restriction: never open outside resources for verdict-only labs.
        if labs[lab_id].feedback_policy == "verdict":
            raise ValueError("External resources are restricted")
        return ["guide", lab_id, "--open", *options]
    raise ValueError("Unsupported action")


def _layout(
    plugin: Path, mailbox: Path, selected: str, notice: str,
    *, view: str = "catalogs", focus_lab: str = "",
) -> str:
    notice = "".join(c if ord(c) >= 32 and ord(c) != 127 else " " for c in notice)[:400]
    fields = {"role": "dashboard", "python": sys.executable, "root": str(Path.cwd()),
              "mailbox": str(mailbox), "selected": selected, "notice": notice,
              "view": view, "focus_lab": focus_lab,
              "lang": langue_a_transmettre()}
    config = "".join(f"        {key} {immersive._quote(value)}\n" for key, value in fields.items())
    return ("layout {\n    pane borderless=true focus=true {\n"
            f"        plugin location={immersive._quote('file:' + str(plugin))} {{\n"
            + config + "        }\n    }\n}\n")


def _request(path: Path, action: str, selected: str, lab: str) -> None:
    # Parent creates the private directory; exclusive creation prevents replacing
    # a request or following a symlink. Never accept arbitrary argv.
    if action not in ACTIONS or not selected or any(len(v) > 1024 or any(ord(c) < 32 or ord(c) == 127 for c in v)
                                    for v in (selected, lab)):
        raise ValueError("Invalid request")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as out:
        json.dump({"action": action, "selected": selected, "lab": lab}, out)


def ouvrir() -> None:
    executable = immersive.verifier()
    plugin = immersive.plugin_experimental()
    if plugin is None:
        raise RuntimeError("DSOXLab WASM plugin required; install the packaged build.")
    selected, notice = "", ""
    view, focus_lab = "catalogs", ""
    env = {**os.environ, "DSOXLAB_LANG": langue_a_transmettre()}
    env.pop("DSOXLAB_LAB_SESSION", None)
    env.pop("DSOXLAB_TARGET", None)
    cli = [sys.executable, "-c", "from dsoxlab.cli import main; main()"]
    while True:
        with tempfile.TemporaryDirectory(prefix="dsoxlab-dashboard-") as directory:
            home = Path(directory)
            mailbox = home / "request.json"
            layout, config = home / "layout.kdl", home / "config.kdl"
            layout.write_text(_layout(plugin, mailbox, selected, notice, view=view, focus_lab=focus_lab), encoding="utf-8")
            # Dashboard has no guest terminal. Reuse the minimal keybinding
            # config, but remove F9 so a new host shell cannot escape handoff.
            # Keep F10/Alt+q as a normal quit without action.
            cfg = immersive.construire_config(SessionSpec(command=[sys.executable]), Path.cwd())
            cfg = "\n".join(line for line in cfg.splitlines() if 'bind "F9"' not in line) + "\n"
            config.write_text(cfg, encoding="utf-8")
            result = subprocess.run([executable, "--config", str(config), "--layout", str(layout)],
                                    env=env, check=False)
            if result.returncode:
                raise RuntimeError(f"Zellij exited with status {result.returncode}")
            if not mailbox.is_file():
                return
            try:
                request = json.loads(mailbox.read_text(encoding="utf-8"))
                action, selected, lab = (request[key] for key in ("action", "selected", "lab"))
                if not all(isinstance(value, str) for value in (action, selected, lab)):
                    raise ValueError("Invalid request")
            except (OSError, ValueError, KeyError, TypeError):
                notice = "Invalid handoff / Transfert invalide"
                selected = ""
                continue
        if action in {"start", "resume", "clean", "guide"}:
            view, focus_lab = "labs", lab
        elif action in {"install", "update", "remove", "use"}:
            view, focus_lab = "catalogs", ""
        try:
            argv = command_for(action, selected, lab)
        except (ValueError, RuntimeError) as exc:
            notice = "Action refused / Action refusée: " + str(exc)
            continue
        # The UI asks before every handoff. Destructive catalogue removal
        # deserves a second TTY confirmation; clean already prompts in CLI.
        if action == "remove":
            answer = input("Remove catalog and its local files? / Supprimer le catalogue et ses fichiers ? [yes/oui] ")
            if answer.strip().lower() not in {"yes", "oui"}:
                notice = "Cancelled / Annulé"
                continue
        if action == "push":
            # The receipt is returned by the real synchronization service.
            # Keep stderr on the host TTY; never pipe it or raw JSON to WASM.
            result = subprocess.run([*cli, *argv, "--json"], env=env, check=False,
                                    stdout=subprocess.PIPE, text=True)
            notice = push_notice(result.returncode, result.stdout)
            print(notice)
        else:
            result = subprocess.run([*cli, *argv], env=env, check=False)
            notice = f"{action}: exit {result.returncode}"
        if result.returncode or action not in {"start", "resume"}:
            input("Enter / Entrée : retour au tableau de bord")


def push_notice(code: int, stdout: str) -> str:
    fr = langue_a_transmettre() == "fr"
    if code != 0:
        return f"Envoi échoué ({code})" if fr else f"Push failed ({code})"
    try:
        receipt = json.loads(stdout)
        if receipt["schema"] != 1 or receipt["dry_run"] is not False:
            raise ValueError("Invalid receipt")
        added, duplicates, total = (receipt[key] for key in ("added", "duplicates", "total"))
        excluded = receipt["excluded"]
        counts = [added, duplicates, total, *excluded.values()]
        if any(type(n) is not int or n < 0 for n in counts):
            raise ValueError("Invalid receipt")
        if type(receipt["written"]) is not bool:
            raise ValueError("Invalid receipt")
        if fr:
            prefix = "Envoi confirmé" if receipt["written"] else "Déjà à jour"
            return f"{prefix} : {added} ajoutées, {duplicates} doublons, {sum(excluded.values())} écartées, {total} sur le site"
        prefix = "Push confirmed" if receipt["written"] else "Already up to date"
        return f"{prefix}: {added} added, {duplicates} duplicates, {sum(excluded.values())} excluded, {total} on portal"
    except (ValueError, KeyError, TypeError, AttributeError):
        return "Accusé de réception indisponible" if fr else "Push receipt unavailable"


def main() -> None:
    # Private host bridge called by WASM using separated arguments. No secrets
    # or untrusted stdout/stderr are sent to the renderer.
    args = sys.argv[1:]
    if len(args) == 2 and args[0] == "snapshot":
        print(json.dumps(snapshot(args[1]), ensure_ascii=False))
    elif len(args) == 5 and args[0] == "request":
        _request(Path(args[1]), args[2], args[3], args[4])
        print('{"schema":1,"accepted":true}')
    else:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
