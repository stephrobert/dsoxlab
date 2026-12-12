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

_CONFIG_TETE = """pane_frames true
default_mode "normal"
on_force_close "quit"
session_serialization false
show_startup_tips false
show_release_notes false
show_setup_screen false
mouse_hover_tips false
context_menu_enabled false
"""
# `context_menu_enabled` : Zellij 0.46 ouvre un menu au clic droit, absent de la 0.45. On le
# coupe pour garder le même espace d'une version à l'autre. La 0.45.1 ignore l'option sans
# refuser la configuration (mesuré).

#: Variable qui coupe la souris de Zellij (`0`, `false`, `non`, `off`). Sans la
#: souris, la console garde sa sélection et son clic droit natifs (coller le
#: presse-papier) ; les boutons du cours ne répondent alors qu'au clavier.
VARIABLE_SOURIS = "DSOXLAB_IMMERSIVE_MOUSE"
VARIABLE_THEME = "DSOXLAB_IMMERSIVE_THEME"
VARIABLE_LAYOUT = "DSOXLAB_IMMERSIVE_LAYOUT"
VARIABLE_LOGO = "DSOXLAB_IMMERSIVE_LOGO"
VARIABLE_CLIPBOARD = "DSOXLAB_IMMERSIVE_CLIPBOARD"
VARIABLE_MULTILINE = "DSOXLAB_IMMERSIVE_MULTILINE_PASTE"
#: Chemin d'un fichier où écrire la disposition au lieu de lancer Zellij. Posée
#: par le tableau de bord, qui ouvre alors la disposition dans un onglet de SA
#: session : aucune session imbriquée, et les labs partagent la même fenêtre.
VARIABLE_FICHIER_DISPOSITION = "DSOXLAB_IMMERSIVE_LAYOUT_FILE"


def disposition_active() -> str:
    """Initial workspace balance; changes never provision or reset a lab."""
    value = os.environ.get(VARIABLE_LAYOUT, "").strip().lower()
    return value if value in {"standard", "reading", "practice", "classic"} else "standard"


def chrome_actif() -> bool:
    """Allow the original two-pane layout, including older local WASM overrides."""
    return disposition_active() != "classic"


def largeur_lecteur() -> str:
    return {"standard": "50%", "reading": "65%", "practice": "35%", "classic": "45%"}[disposition_active()]


def theme_actif() -> str:
    """Palette of the reader. Keep a classic fallback for limited terminals."""
    value = os.environ.get(VARIABLE_THEME, "").strip().lower()
    return value if value in {"dark", "light", "contrast", "classic"} else "dark"


def logo_actif() -> bool:
    return theme_actif() != "classic" and os.environ.get(VARIABLE_LOGO, "").strip().lower() not in {
        "0", "false", "non", "no", "off",
    }


def commande_presse_papiers() -> str | None:
    """Only fixed, known commands; OSC 52 stays available for remote clients."""
    mode = os.environ.get(VARIABLE_CLIPBOARD, "auto").strip().lower()
    if mode == "osc52" or any(os.environ.get(key) for key in ("SSH_CONNECTION", "SSH_CLIENT", "SSH_TTY")):
        return None
    if mode == "auto":
        if os.environ.get("WSL_DISTRO_NAME") and shutil.which("clip.exe"):
            return "clip.exe"
        if os.environ.get("WAYLAND_DISPLAY") and shutil.which("wl-copy"):
            return "wl-copy"
        if os.environ.get("DISPLAY") and shutil.which("xclip"):
            return "xclip -selection clipboard"
        if sys.platform == "darwin" and shutil.which("pbcopy"):
            return "pbcopy"
        return None
    commands = {"wayland": ("wl-copy", "wl-copy"), "x11": ("xclip", "xclip -selection clipboard"),
                "mac": ("pbcopy", "pbcopy"), "wsl": ("clip.exe", "clip.exe")}
    command = commands.get(mode)
    return command[1] if command and shutil.which(command[0]) else None


def souris_active() -> bool:
    """La souris de Zellij est active, sauf préférence contraire."""
    from ..preferences import get

    return get("interface.mouse") is True


def console_windows_limitee() -> bool:
    """WSL sans Windows Terminal : la console standard de Windows, aux limites connues.

    Le Terminal Windows pose `WT_SESSION` et le transmet à WSL ; la console
    standard (`cmd`) ne le fait pas. Elle gère mal l'Unicode large (emoji) et
    certaines séquences de terminal : des carrés, ou du texte brut à la place
    d'une séquence qu'elle ne comprend pas. C'est un avertissement, jamais un
    refus : la session s'ouvre quand même.
    """
    try:
        noyau = Path("/proc/sys/kernel/osrelease").read_text(encoding="utf-8").lower()
    except OSError:
        noyau = ""
    sous_wsl = bool(os.environ.get("WSL_DISTRO_NAME")) or "microsoft" in noyau
    return sous_wsl and not os.environ.get("WT_SESSION")


def _touches_du_lab(commande: str, spec: SessionSpec, root: Path) -> str:
    """Un lab lancé seul : F9 ouvre un second terminal, F10 et Alt+q quittent."""
    return (
        f"        bind \"F9\" {{ Run {commande} {{ floating true; "
        f"cwd {_quote(str(spec.cwd or root))}; name {_quote(_('immersive_nouveau_terminal'))}; }}; }}\n"
        '        bind "F10" "Alt q" { Quit; }\n'
    )


#: L'espace de formation : plusieurs labs partagent la session, chacun dans son onglet.
#: Alt+q et F2 reviennent au tableau de bord (onglet 1), Alt+w ferme l'onglet du lab. F10
#: demande au tableau de bord de quitter (#479) : il quitte aussitôt si aucun programme ne
#: tourne dans un terminal de lab, sinon il demande confirmation en le nommant. Le message
#: n'a pas d'adresse : Zellij le diffuse à tous les plugins, et seul le tableau de bord le
#: traite. Pas de F9 : « un terminal pour CE lab » n'a pas de sens ici.
_TOUCHES_DE_L_ESPACE = (
    '        bind "F10" { MessagePlugin { name "dsoxlab_quit"; }; }\n'
    '        bind "Alt q" "F2" { GoToTab 1; }\n'
    '        bind "Alt w" { CloseTab; }\n'
)


def construire_config(spec: SessionSpec, root: Path, *, espace: bool = False) -> str:
    """La configuration Zellij : touches de l'espace, souris, et selon le profil F9 ou les onglets.

    Deux profils, qui ne diffèrent que par la fin de `keybinds`. Le profil par défaut est un lab
    lancé seul : F9 ouvre un terminal flottant avec la MÊME session que le terminal du lab (le
    même répertoire et, pour un lab VM, la même connexion SSH), il se ferme avec `exit`. Le
    profil `espace` est celui de la session de l'espace de formation. Il est construit ici,
    et non en réécrivant le texte du premier : un remplacement de chaîne qui ne trouve plus sa
    cible ne dit rien, et Alt+q quitterait Zellij sans qu'aucun test le voie.
    """
    commande = " ".join(_quote(a) for a in _argv_de_session(spec))
    clipboard = commande_presse_papiers()
    souris = "true" if souris_active() else "false"
    return (
        # Le focus suit la souris : un collage (Shift+clic droit, Ctrl+Shift+V) arrive dans le
        # pane survolé, et non dans le cours resté actif. Sans souris, l'option n'a aucun effet.
        f"mouse_mode {souris}\nfocus_follows_mouse {souris}\n"
        + _CONFIG_TETE
        + (f"copy_command {_quote(clipboard)}\n" if clipboard else "")
        + "keybinds clear-defaults=true {\n"
        "    normal {\n"
        '        bind "F3" { Resize "Decrease"; }\n'
        '        bind "F4" { Resize "Increase"; }\n'
        '        bind "F5" { ToggleFocusFullscreen; }\n'
        '        bind "F6" { SwitchFocus; }\n'
        '        bind "F7" { MoveFocus "Up"; }\n'
        '        bind "F8" { MoveFocus "Down"; }\n'
        + (_TOUCHES_DE_L_ESPACE if espace else _touches_du_lab(commande, spec, root))
        + "    }\n}\n"
    )


def commande_zellij(executable: str, dossier: Path, config: Path, disposition: Path) -> list[str]:
    """La ligne qui lance Zellij sur la disposition de dsoxlab.

    ``--config-dir`` pointe sur le dossier jetable de la session. Sans lui,
    Zellij 0.45.1 ignore ``--layout`` sur un compte qui n'a pas de
    ``~/.config/zellij`` : il ouvre sa disposition par défaut, un shell nu, et
    le plugin ne se charge jamais. Mesuré le 2026-12-10 sur une VM Ubuntu
    24.04 neuve : quatre essais sur quatre sans le dossier, aucun échec avec.
    C'est le cas de tout débutant, et aucun poste de développement ne le voit,
    puisque le dossier y existe depuis longtemps.
    """
    return [executable, "--config-dir", str(dossier), "--config", str(config),
            "--layout", str(disposition)]


def commande_zellij_espace(executable: str, dossier: Path, config: Path, disposition: Path,
                           session: str) -> list[str]:
    """La ligne qui crée la session NOMMÉE de l'espace de formation (issue #468).

    ``--new-session-with-layout`` et non ``--layout`` : avec ``--session``,
    ``--layout`` ajoute un onglet à une session existante, et refuse de créer
    celle qui manque (« Session 'x' not found », mesuré sur Zellij 0.45.1). Le
    nom fixe permet à `dsoxlab tui` de retrouver la session au lancement suivant.
    """
    return [executable, "--config-dir", str(dossier), "--config", str(config),
            "--new-session-with-layout", str(disposition), "--session", session]


def verifier(*, espace: bool = False) -> str:
    """Refuser avant le setup si le terminal ne peut pas accueillir l'espace.

    ``espace`` : l'appel vient de ``dsoxlab tui``. Les refus nomment alors la
    commande tapée ; ils parlaient de ``--immersive``, une option que la
    personne n'avait pas écrite.
    """
    prefixe = "tui" if espace else "immersive"
    executable = shutil.which("zellij")
    if executable is None:
        raise RuntimeError(_(f"{prefixe}_missing"))
    # Nested sessions stay refused, except for the dashboard: it asked for the
    # layout in a file, and opens it as a tab of its own session.
    if os.environ.get("ZELLIJ") and not os.environ.get(VARIABLE_FICHIER_DISPOSITION):
        raise RuntimeError(_(f"{prefixe}_nested"))
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise RuntimeError(_(f"{prefixe}_tty"))
    _exiger_version_minimale(executable, prefixe)
    return executable


def _exiger_version_minimale(executable: str, prefixe: str) -> None:
    """Refuser un Zellij antérieur à la version minimale (0.45.1).

    Une version illisible ne bloque pas : on ne refuse pas l'espace sur une mesure
    qui n'a pas eu lieu. `doctor` la signale, lui, en « non mesuré ».
    """
    from .doctor_controles.remedes import ZELLIJ_MINIMUM, ZELLIJ_MINIMUM_TEXTE, lire_version_zellij

    try:
        sortie = subprocess.run([executable, "--version"], check=False, capture_output=True,
                                text=True, timeout=10).stdout or ""
    except (OSError, subprocess.TimeoutExpired):
        return
    version = lire_version_zellij(sortie)
    if version is not None and version < ZELLIJ_MINIMUM:
        raise RuntimeError(_(f"{prefixe}_zellij_trop_ancien", version=".".join(map(str, version)),
                             minimum=ZELLIJ_MINIMUM_TEXTE))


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


def _dans_un_tableau_de_bord() -> bool:
    """Le lab s'ouvre dans un onglet du tableau de bord : Alt+q y revient au lieu de quitter."""
    return bool(os.environ.get(VARIABLE_FICHIER_DISPOSITION))


def _titre_affichable(title: str) -> str:
    """Le titre du lab, pour l'affichage seul : sans caractère de contrôle, et borné."""
    return "".join(c if ord(c) >= 32 and ord(c) != 127 else " " for c in title).strip()[:120]


def _plugin_pane(
    plugin: Path, root: Path, lab_id: str, target: str | None, *, draft: bool,
    global_chrome: bool = False, title: str = "",
) -> str:
    fields = {
        "python": sys.executable,
        "root": str(root),
        "lab": lab_id,
        "lab_title": _titre_affichable(title),
        "tabs": "true" if _dans_un_tableau_de_bord() else "false",
        "target": target or "",
        "lang": langue_a_transmettre(),
        "draft": "true" if draft else "false",
        "theme": theme_actif(),
        "global_chrome": "true" if global_chrome else "false",
        "multiline_paste": "true" if os.environ.get(VARIABLE_MULTILINE) == "1" else "false",
    }
    config = "".join(f"        {key} {_quote(value)}\n" for key, value in fields.items())
    return (
        # Sans cadre : le titre du cadre affichait l'adresse du plugin, et le
        # plugin dessine déjà son propre en-tête.
        f'pane size="{largeur_lecteur() if global_chrome else "45%"}" borderless=true {{\n'
        f"    plugin location={_quote('file:' + str(plugin))} {{\n"
        + config + "    }\n}\n"
    )


def _argv_de_session(spec: SessionSpec) -> list[str]:
    """La commande du terminal de travail, son environnement compris (préfixe `env`)."""
    argv = spec.command
    if spec.env:
        argv = ["env", *(f"{key}={value}" for key, value in spec.env.items()), *argv]
    return argv


def _chrome_pane(
    plugin: Path, role: str, lab_id: str, target: str | None, title: str = "",
    session: tuple[SessionSpec, Path] | None = None,
) -> str:
    """A passive full-width pane; no interpreter or repository access supplied.

    `session` : pour la barre au-dessus du terminal, la commande et le dossier du terminal
    de travail. Son bouton « Scinder » rouvre la MÊME session dans un terminal placé
    dessous : même dossier pour un lab shell, même connexion SSH pour un lab VM.
    """
    fields = {
        "tabs": "true" if _dans_un_tableau_de_bord() else "false",
        "role": role,
        "lab": lab_id,
        "lab_title": _titre_affichable(title),
        "target": target or "",
        "lang": langue_a_transmettre(),
        "theme": theme_actif(),
    }
    if role == "header":
        # Le bouton « ? Aide » ouvre l'aide dans un pane flottant : le même plugin, rôle `help`.
        fields["self_url"] = "file:" + str(plugin)
        # La version en cours, affichée à gauche du bouton d'aide.
        from .. import __version__

        fields["version"] = __version__
    if session is not None:
        spec, root = session
        argv = _argv_de_session(spec)
        for mot in argv:
            _quote(mot)  # refuse un caractère de contrôle, comme pour le terminal lui-même
        fields["split_cmd"] = json.dumps(argv, ensure_ascii=False)
        fields["split_cwd"] = str(spec.cwd or root)
    config = "".join(f"        {key} {_quote(value)}\n" for key, value in fields.items())
    # La barre au-dessus du terminal prend DEUX lignes : Zellij trace la bordure du terminal
    # voisin sur la dernière ligne d'un pane sans cadre placé dans un split. Avec une seule
    # ligne, la barre n'était jamais visible (mesuré sur Zellij 0.45.1 et 0.46.1).
    height = 5 if role == "header" and logo_actif() else 2 if role == "pastebar" else 1
    return (
        f'pane size={height} borderless=true {{\n'
        f"    plugin location={_quote('file:' + str(plugin))} {{\n"
        + config + "    }\n}\n"
    )


def _terminal_pane(name: str, spec: SessionSpec, root: Path, flags: str) -> str:
    """Apply the session environment only to its own process, not to check."""
    return _pane(name, _argv_de_session(spec), spec.cwd or root, flags)


def _titre_court(nom: str) -> str:
    """Le titre d'un terminal sans ses raccourcis : « Terminal local - F6 … » donne « Terminal local »."""
    return nom.split(" - ", 1)[0].strip() or nom


def _terminaux(
    root: Path, spec: SessionSpec, additional: tuple[tuple[str, SessionSpec], ...],
    *, primary_name: str | None, court: bool = False,
) -> str:
    """Les terminaux du lab. `court` : la barre du bas affiche déjà les raccourcis, le titre
    du panneau ne les répète pas. Sans elle (disposition sans plugin), il reste le seul
    endroit qui dit comment quitter, et garde donc ses raccourcis."""
    name = primary_name or _("immersive_terminal")
    if court:
        name = _titre_court(name)
        additional = tuple((_titre_court(label), session) for label, session in additional)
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
    title: str = "",
) -> str:
    """Un terminal de travail et les hôtes du lab, sans toucher aux autres cibles.

    `title` est le titre du lab : l'en-tête l'affiche à la place de l'identifiant,
    comme le fait le tableau de bord. Les commandes, elles, gardent `lab_id`.
    """
    chrome = plugin is not None and chrome_actif()
    terminal = _terminaux(root, spec, additional, primary_name=primary_name, court=chrome)
    if plugin is not None:
        reader = _plugin_pane(plugin, root, lab_id, target, draft=draft, global_chrome=chrome, title=title)
        if chrome:
            # A one-row bar above the terminal: the paste button lives next to where the text lands.
            terminal = (
                'pane split_direction="horizontal" {\n'
                + _chrome_pane(plugin, "pastebar", lab_id, target, title, session=(spec, root))
                + terminal + "}\n"
            )
        body = '    pane split_direction="vertical" {\n' + reader + terminal + "    }\n"
        if chrome:
            return (
                "layout {\n" + _chrome_pane(plugin, "header", lab_id, target, title)
                + body + _chrome_pane(plugin, "footer", lab_id, target, title) + "}\n"
            )
        return "layout {\n" + body + "}\n"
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
    if console_windows_limitee():
        from ..reporting import warn

        warn(_("immersive_console_wsl"))
    try:
        layout = construire_layout(
            root, lab.id, selected, spec, draft=lab.is_draft,
            plugin=plugin_experimental(), additional=extra, primary_name=name,
            title=lab.title,
        )
    except ValueError as exc:
        raise RuntimeError(str(exc)) from exc

    cible = os.environ.get(VARIABLE_FICHIER_DISPOSITION)
    if cible:
        # Tableau de bord : on écrit la disposition, il l'ouvre dans un onglet.
        fichier = Path(cible)
        fichier.write_text(layout, encoding="utf-8")
        fichier.chmod(0o600)
        return
    with tempfile.TemporaryDirectory(prefix="dsoxlab-zellij-") as directory:
        config = Path(directory) / "config.kdl"
        disposition = Path(directory) / "layout.kdl"
        config.write_text(construire_config(spec, root), encoding="utf-8")
        disposition.write_text(layout, encoding="utf-8")
        env = {**os.environ, "DSOXLAB_LANG": langue_a_transmettre()}
        env.pop("DSOXLAB_LAB_SESSION", None)
        if selected is not None:
            env["DSOXLAB_TARGET"] = selected
        else:
            env.pop("DSOXLAB_TARGET", None)
        try:
            result = subprocess.run(
                commande_zellij(executable, Path(directory), config, disposition),
                cwd=root,
                env=env,
                check=False,
            )
        except KeyboardInterrupt:
            raise Interrupted(Stage.SESSION) from None
        if result.returncode:
            raise RuntimeError(_("immersive_failed", code=result.returncode))
