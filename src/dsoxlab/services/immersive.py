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
from ..models.runtime import RuntimeType
from ..runtimes.base import SessionSpec
from ..runtimes.shell import ShellRuntime
from ..runtimes.vm import VmRuntime, resoudre_target

_CONFIG = """mouse_mode true
pane_frames true
default_mode "normal"
on_force_close "quit"
session_serialization false
show_startup_tips false
show_release_notes false
keybinds clear-defaults=true {
    normal {
        bind "F6" { SwitchFocus; }
        bind "F7" { MoveFocus "Up"; }
        bind "F8" { MoveFocus "Down"; }
        bind "F10" "Alt q" { Quit; }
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
    if lab.runtime.type not in (RuntimeType.SHELL, RuntimeType.VM, RuntimeType.KVM, RuntimeType.INCUS):
        raise RuntimeError(_("immersive_vm_only"))
    executable = verifier()
    plugin_experimental()
    return executable


def plugin_embarque() -> Path | None:
    """Le plugin livré dans le paquet, ou None s'il n'y est pas (source sans build)."""
    chemin = Path(__file__).resolve().parent.parent / "plugins" / "dsoxlab-ui.wasm"
    return chemin if chemin.is_file() else None


def plugin_experimental() -> Path | None:
    """Le plugin WASM à charger : celui de l'environnement, sinon celui du paquet.

    `DSOXLAB_ZELLIJ_PLUGIN` reste prioritaire (tester un plugin local). Rien
    n'est téléchargé : le fichier du paquet est celui de la roue installée, et
    il ne sert que si l'utilisateur a demandé `--immersive`.
    """
    value = os.environ.get("DSOXLAB_ZELLIJ_PLUGIN")
    chemin = Path(value).expanduser().resolve() if value else plugin_embarque()
    if chemin is None:
        return None
    path = chemin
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
    plugin: Path, root: Path, lab_id: str, target: str | None, *, draft: bool,
) -> str:
    fields = {
        "python": sys.executable,
        "root": str(root),
        "lab": lab_id,
        "target": target or "",
        "lang": langue_a_transmettre(),
        "draft": "true" if draft else "false",
    }
    config = "".join(f"        {key} {_quote(value)}\n" for key, value in fields.items())
    return (
        # Sans cadre : le titre du cadre affichait l'adresse du plugin, et le
        # plugin dessine déjà son propre en-tête.
        'pane size="45%" borderless=true {\n'
        f"    plugin location={_quote('file:' + str(plugin))} {{\n"
        + config + "    }\n}\n"
    )


def _terminal_pane(name: str, spec: SessionSpec, root: Path, flags: str) -> str:
    """Apply the session environment only to its own process, not to check."""
    argv = spec.command
    if spec.env:
        argv = ["env", *(f"{key}={value}" for key, value in spec.env.items()), *argv]
    return _pane(name, argv, spec.cwd or root, flags)


def _terminaux(
    root: Path, spec: SessionSpec, additional: tuple[tuple[str, SessionSpec], ...],
    *, primary_name: str | None,
) -> str:
    name = primary_name or _("immersive_terminal")
    if not additional:
        return _terminal_pane(name, spec, root, "focus=true")
    return (
        'pane stacked=true {\n'
        + _terminal_pane(name, spec, root, "expanded=true focus=true")
        + "".join(_terminal_pane(label, session, root, "") for label, session in additional)
        + "}\n"
    )


def construire_layout(
    root: Path, lab_id: str, target: str | None, spec: SessionSpec, *, draft: bool = False,
    plugin: Path | None = None,
    additional: tuple[tuple[str, SessionSpec], ...] = (),
    primary_name: str | None = None,
) -> str:
    """Un terminal de travail et les hôtes du lab, sans toucher aux autres cibles."""
    terminal = _terminaux(root, spec, additional, primary_name=primary_name)
    if plugin is not None:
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
    validation = [*cli, "check", lab_id, *options]
    if target is not None:
        validation = [*cli, "check", lab_id, "--target", target, *options]
    challenge = _pane(
        _("immersive_challenge"), [*cli, "challenge", lab_id, *options],
        root, "expanded=true",
    )
    cours = _pane(_("immersive_course"), course, root)
    check = _pane(_("immersive_check"), validation, root, "start_suspended=true")
    return (
        'layout {\n    pane split_direction="vertical" {\n'
        '        pane size="45%" stacked=true {\n'
        + challenge + cours + check
        + "        }\n" + terminal + "    }\n}\n"
    )


def _sessions(
    lab: LabDefinition, target: str | None,
) -> tuple[str | None, str | None, SessionSpec, tuple[tuple[str, SessionSpec], ...]]:
    """Reuse runtime session specs, including the correct local working directory."""
    if lab.runtime.type == RuntimeType.SHELL:
        return None, _("immersive_local_terminal"), ShellRuntime().session_spec(lab), ()
    resolved = resoudre_target(lab, target)
    runtime = VmRuntime()
    spec = runtime.session_spec(lab, target_name=resolved.name)
    local = lab.runtime.session == "local"
    name = _("immersive_local_terminal") if local else None
    extra = tuple(
        (host, runtime.host_session_spec(lab, host))
        for host in resolved.hosts()
        if local or host != resolved.host
    )
    return resolved.name, name, spec, extra


def ouvrir(executable: str, root: Path, lab: LabDefinition, target: str | None) -> None:
    """Ouvrir après libération du verrou du dépôt, comme la session normale."""
    selected, name, spec, extra = _sessions(lab, target)
    try:
        layout = construire_layout(
            root, lab.id, selected, spec, draft=lab.is_draft,
            plugin=plugin_experimental(), additional=extra, primary_name=name,
        )
    except ValueError as exc:
        raise RuntimeError(str(exc)) from exc

    with tempfile.TemporaryDirectory(prefix="dsoxlab-zellij-") as directory:
        config = Path(directory) / "config.kdl"
        disposition = Path(directory) / "layout.kdl"
        config.write_text(_CONFIG, encoding="utf-8")
        disposition.write_text(layout, encoding="utf-8")
        env = {**os.environ, "DSOXLAB_LANG": langue_a_transmettre()}
        env.pop("DSOXLAB_LAB_SESSION", None)
        if selected is not None:
            env["DSOXLAB_TARGET"] = selected
        else:
            env.pop("DSOXLAB_TARGET", None)
        try:
            result = subprocess.run(
                [executable, "--config", str(config), "--layout", str(disposition)],
                cwd=root,
                env=env,
                check=False,
            )
        except KeyboardInterrupt:
            raise Interrupted(Stage.SESSION) from None
        if result.returncode:
            raise RuntimeError(_("immersive_failed", code=result.returncode))
