"""Espace de travail Zellij local : aucun agent ni secret envoyé aux VM."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from ..i18n import _, langue_a_transmettre
from ..interrupt import Interrupted, Stage
from ..models.lab import LabDefinition
from ..runtimes.base import SessionSpec
from ..runtimes.vm import VmRuntime, resoudre_target

_CONFIG = """mouse_mode true
pane_frames true
default_mode "normal"
on_force_close "quit"
session_serialization false
keybinds clear-defaults=true {
    normal {
        bind "F6" { SwitchFocus; }
        bind "F10" { Quit; }
    }
}
"""


def verifier() -> str:
    """Refuser avant le setup si le terminal ne peut pas accueillir l'espace."""
    executable = shutil.which("zellij")
    if executable is None:
        raise RuntimeError(_("immersive_missing"))
    if os.environ.get("ZELLIJ"):
        raise RuntimeError(_("immersive_nested"))
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise RuntimeError(_("immersive_tty"))
    return executable


def verifier_lab(lab: LabDefinition) -> str:
    """Même précontrôle pour start et run, avant toute écriture."""
    if lab.runtime.type.value not in ("vm", "kvm", "incus") or lab.runtime.session == "local":
        raise RuntimeError(_("immersive_vm_only"))
    executable = verifier()
    plugin_experimental()
    return executable


def plugin_experimental() -> Path | None:
    """Explicit local opt-in; never download or auto-enable a plugin."""
    value = os.environ.get("DSOXLAB_ZELLIJ_PLUGIN")
    if not value:
        return None
    path = Path(value).expanduser().resolve()
    if path.suffix != ".wasm" or not path.is_file():
        raise RuntimeError(_("immersive_plugin_missing"))
    try:
        with path.open("rb") as stream:
            if stream.read(8) != b"\x00asm\x01\x00\x00\x00":
                raise RuntimeError(_("immersive_plugin_invalid"))
    except OSError as exc:
        raise RuntimeError(_("immersive_plugin_invalid")) from exc
    return path


def _quote(value: str) -> str:
    # KDL et JSON partagent l'échappement des guillemets et antislashs.
    # Les contrôles et les retours à la ligne n'ont rien à faire dans un argv.
    if any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise ValueError(_("immersive_invalid_argument"))
    return json.dumps(value, ensure_ascii=False)


def _pane(name: str, argv: list[str], cwd: Path, flags: str = "") -> str:
    """Un argv reste un argv, jamais une commande interprétée par un shell."""
    args = " ".join(_quote(a) for a in argv[1:])
    return (
        f"pane name={_quote(name)} command={_quote(argv[0])} "
        f"cwd={_quote(str(cwd))} {flags} {{\n"
        f"    args {args}\n"
        "}\n"
    )


def _plugin_pane(
    plugin: Path, root: Path, lab_id: str, target: str, *, draft: bool,
) -> str:
    fields = {
        "python": sys.executable,
        "root": str(root),
        "lab": lab_id,
        "target": target,
        "lang": langue_a_transmettre(),
        "draft": "true" if draft else "false",
    }
    config = "".join(f"        {key} {_quote(value)}\n" for key, value in fields.items())
    return (
        'pane size="45%" {\n'
        f"    plugin location={_quote('file:' + str(plugin))} {{\n"
        + config + "    }\n}\n"
    )


def construire_layout(
    root: Path, lab_id: str, target: str, spec: SessionSpec, *, draft: bool = False,
    plugin: Path | None = None,
) -> str:
    """Un seul SSH persistant ; les autres panneaux restent sur le poste."""
    if plugin is not None:
        terminal = _pane(_("immersive_terminal"), spec.command, spec.cwd or root, "focus=true")
        return (
            'layout {\n    pane split_direction="vertical" {\n'
            + _plugin_pane(plugin, root, lab_id, target, draft=draft)
            + terminal + "    }\n}\n"
        )
    cli = [sys.executable, "-c", "from dsoxlab.cli import main; main()"]
    options = ["--lab-home", str(root)]
    course = [*cli, "course", lab_id, *options]
    if draft:
        course.append("--drafts")
    challenge = _pane(
        _("immersive_challenge"), [*cli, "challenge", lab_id, *options],
        root, "expanded=true",
    )
    cours = _pane(_("immersive_course"), course, root)
    check = _pane(
        _("immersive_check"), [*cli, "check", lab_id, "--target", target, *options],
        root, "start_suspended=true",
    )
    terminal = _pane(
        _("immersive_terminal"), spec.command, spec.cwd or root, "focus=true",
    )
    return (
        'layout {\n    pane split_direction="vertical" {\n'
        '        pane size="45%" stacked=true {\n'
        + challenge + cours + check
        + "        }\n" + terminal + "    }\n}\n"
    )


def ouvrir(executable: str, root: Path, lab: LabDefinition, target: str | None) -> None:
    """Ouvrir après libération du verrou du dépôt, comme la session normale."""
    resolved = resoudre_target(lab, target)
    spec = VmRuntime().session_spec(lab, target_name=resolved.name)
    try:
        layout = construire_layout(
            root, lab.id, resolved.name, spec, draft=lab.is_draft,
            plugin=plugin_experimental(),
        )
    except ValueError as exc:
        raise RuntimeError(str(exc)) from exc

    with tempfile.TemporaryDirectory(prefix="dsoxlab-zellij-") as directory:
        config = Path(directory) / "config.kdl"
        disposition = Path(directory) / "layout.kdl"
        config.write_text(_CONFIG, encoding="utf-8")
        disposition.write_text(layout, encoding="utf-8")
        try:
            result = subprocess.run(
                [executable, "--config", str(config), "--layout", str(disposition)],
                cwd=root,
                env={**os.environ, "DSOXLAB_TARGET": resolved.name,
                     "DSOXLAB_LANG": langue_a_transmettre()},
                check=False,
            )
        except KeyboardInterrupt:
            raise Interrupted(Stage.SESSION) from None
        if result.returncode:
            raise RuntimeError(_("immersive_failed", code=result.returncode))
