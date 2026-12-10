"""The WASM workspace is explicit; the ordinary immersive layout stays available."""

from pathlib import Path

import pytest

from dsoxlab.runtimes.base import SessionSpec
from dsoxlab.services import immersive


def test_plugin_not_selected_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DSOXLAB_ZELLIJ_PLUGIN", raising=False)
    monkeypatch.setattr(immersive, "plugin_embarque", lambda: None)
    assert immersive.plugin_experimental() is None


def test_packaged_plugin_is_used_without_environment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = tmp_path / "dsoxlab-ui.wasm"
    path.write_bytes(b"\x00asm\x01\x00\x00\x00")
    monkeypatch.delenv("DSOXLAB_ZELLIJ_PLUGIN", raising=False)
    monkeypatch.setattr(immersive, "plugin_embarque", lambda: path)
    assert immersive.plugin_experimental() == path


def test_environment_overrides_packaged_plugin(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    packaged = tmp_path / "packaged.wasm"
    local = tmp_path / "local.wasm"
    for chemin in (packaged, local):
        chemin.write_bytes(b"\x00asm\x01\x00\x00\x00")
    monkeypatch.setenv("DSOXLAB_ZELLIJ_PLUGIN", str(local))
    monkeypatch.setattr(immersive, "plugin_embarque", lambda: packaged)
    assert immersive.plugin_experimental() == local


def test_invalid_packaged_plugin_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = tmp_path / "dsoxlab-ui.wasm"
    path.write_text("not wasm", encoding="utf-8")
    monkeypatch.delenv("DSOXLAB_ZELLIJ_PLUGIN", raising=False)
    monkeypatch.setattr(immersive, "plugin_embarque", lambda: path)
    with pytest.raises(RuntimeError):
        immersive.plugin_experimental()


def test_local_plugin_header(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = tmp_path / "plugin.wasm"
    path.write_bytes(b"\x00asm\x01\x00\x00\x00")
    monkeypatch.setenv("DSOXLAB_ZELLIJ_PLUGIN", str(path))
    assert immersive.plugin_experimental() == path


def test_missing_plugin(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DSOXLAB_ZELLIJ_PLUGIN", str(tmp_path / "missing.wasm"))
    with pytest.raises(RuntimeError):
        immersive.plugin_experimental()


def test_invalid_plugin(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = tmp_path / "plugin.wasm"
    path.write_text("not wasm", encoding="utf-8")
    monkeypatch.setenv("DSOXLAB_ZELLIJ_PLUGIN", str(path))
    with pytest.raises(RuntimeError):
        immersive.plugin_experimental()


def test_plugin_layout_uses_fixed_context(tmp_path: Path) -> None:
    spec = SessionSpec(command=["ssh", "student@server"])
    plugin = tmp_path / "local plugin.wasm"
    layout = immersive.construire_layout(tmp_path, "lab", "target", spec, plugin=plugin)
    assert f'plugin location="file:{plugin}"' in layout
    assert 'lab "lab"' in layout
    assert 'target "target"' in layout
    assert 'command="ssh"' in layout
    assert "start_suspended" not in layout
    assert "stacked=true" not in layout
    default = immersive.construire_layout(tmp_path, "lab", "target", spec)
    assert "start_suspended=true" in default
    assert "plugin location" not in default


def test_modern_chrome_is_passive_and_classic_is_available(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv(immersive.VARIABLE_LAYOUT, raising=False)
    monkeypatch.setenv(immersive.VARIABLE_THEME, "dark")
    monkeypatch.setenv(immersive.VARIABLE_LOGO, "1")
    spec = SessionSpec(command=["bash"])
    plugin = tmp_path / "plugin.wasm"
    layout = immersive.construire_layout(tmp_path, "demo", None, spec, plugin=plugin)
    assert layout.count('pane size=1 borderless=true') == 2  # footer + paste bar
    assert 'pane size=5 borderless=true' in layout
    assert 'role "header"' in layout
    assert 'role "footer"' in layout
    assert 'global_chrome "true"' in layout
    assert layout.count('python "') == 1
    assert layout.count('root "') == 1
    assert 'pane size="50%"' in layout
    monkeypatch.setenv(immersive.VARIABLE_LAYOUT, "classic")
    legacy = immersive.construire_layout(tmp_path, "demo", None, spec, plugin=plugin)
    assert legacy.count("plugin location=") == 1
    assert 'pane size="45%"' in legacy
    assert 'global_chrome "false"' in legacy


def test_logo_can_be_disabled(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(immersive.VARIABLE_LOGO, "0")
    monkeypatch.delenv(immersive.VARIABLE_LAYOUT, raising=False)
    layout = immersive.construire_layout(
        tmp_path, "demo", None, SessionSpec(command=["bash"]), plugin=tmp_path / "plugin.wasm",
    )
    assert layout.count("pane size=1 borderless=true") == 3  # footer, header and paste bar
    assert "pane size=5 borderless=true" not in layout


def test_clipboard_selection_and_remote_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in ("SSH_CONNECTION", "SSH_CLIENT", "SSH_TTY", "WSL_DISTRO_NAME", "DISPLAY"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("WAYLAND_DISPLAY", "wayland-0")
    monkeypatch.setenv(immersive.VARIABLE_CLIPBOARD, "auto")
    monkeypatch.setattr(immersive.shutil, "which", lambda name: "/usr/bin/wl-copy" if name == "wl-copy" else None)
    assert immersive.commande_presse_papiers() == "wl-copy"
    monkeypatch.setenv("SSH_CONNECTION", "remote")
    assert immersive.commande_presse_papiers() is None
    monkeypatch.delenv("SSH_CONNECTION")
    monkeypatch.setenv(immersive.VARIABLE_CLIPBOARD, "osc52")
    assert immersive.commande_presse_papiers() is None


@pytest.mark.parametrize(("mode", "width"), [("standard", "50%"), ("reading", "65%"), ("practice", "35%")])
def test_workspace_layout_presets(mode: str, width: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(immersive.VARIABLE_LAYOUT, mode)
    spec = SessionSpec(command=["bash"])
    layout = immersive.construire_layout(tmp_path, "demo", None, spec, plugin=tmp_path / "plugin.wasm")
    assert f'pane size="{width}" borderless=true' in layout
    assert layout.count('command="bash"') == 1
    config = immersive.construire_config(spec, tmp_path)
    assert 'bind "F3" { Resize "Decrease"; }' in config
    assert 'bind "F4" { Resize "Increase"; }' in config


def test_paste_bar_sits_above_the_terminal(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(immersive.VARIABLE_LAYOUT, raising=False)
    layout = immersive.construire_layout(
        tmp_path, "demo", None, SessionSpec(command=["bash"]), plugin=tmp_path / "plugin.wasm",
    )
    assert 'role "pastebar"' in layout
    assert layout.index('role "pastebar"') < layout.index("pane name=")


def test_reader_gets_the_lab_title_and_knows_where_alt_q_leads(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Le lecteur affiche le titre du lab, et sait si Alt+q revient au tableau de bord."""
    monkeypatch.delenv(immersive.VARIABLE_LAYOUT, raising=False)
    monkeypatch.delenv(immersive.VARIABLE_FICHIER_DISPOSITION, raising=False)
    spec = SessionSpec(command=["bash"])
    plugin = tmp_path / "plugin.wasm"
    alone = immersive.construire_layout(
        tmp_path, "demo", None, spec, plugin=plugin, title="Services\tsystemd \"vite\"\n",
    )
    # Header, reader, paste bar and footer: the same title, without control characters.
    assert alone.count('lab_title "Services systemd \\"vite\\""') == 4
    assert alone.count('tabs "false"') == 4
    assert 'tabs "true"' not in alone
    # The identifier stays what the commands use.
    assert alone.count('lab "demo"') == 4
    monkeypatch.setenv(immersive.VARIABLE_FICHIER_DISPOSITION, str(tmp_path / "layout.kdl"))
    in_dashboard = immersive.construire_layout(tmp_path, "demo", None, spec, plugin=plugin)
    assert in_dashboard.count('tabs "true"') == 4
    assert in_dashboard.count('lab_title ""') == 4


@pytest.mark.parametrize("lang", ["fr", "en"])
def test_terminal_names_promise_only_what_every_session_does(lang: str) -> None:
    """Alt+q quitte ou revient au tableau de bord selon la session : le nom du panneau ne cite que F10."""
    from dsoxlab.i18n import _load

    strings = _load(lang)
    for key in ("immersive_terminal", "immersive_local_terminal", "immersive_console_wsl"):
        assert "Alt+q" not in strings[key], key
        assert "F10" in strings[key], key


# Zellij retire ces clés de la configuration d'un plugin avant de la lui donner
# (zellij-utils 0.44.3, `PluginUserConfiguration::new`). Une clé de cette liste
# n'arrive jamais : le titre du lab a ainsi disparu de l'en-tête sans un mot.
_CLES_RESERVEES_ZELLIJ = frozenset({
    "hold_on_close", "hold_on_start", "cwd", "name", "direction", "floating",
    "move_to_focused_tab", "launch_new", "payload", "skip_cache", "title",
    "in_place", "skip_plugin_cache",
})


def _cles_des_plugins(layout: str) -> set[str]:
    """Les clés de configuration posées dans les blocs `plugin location=… { … }`."""
    cles: set[str] = set()
    dedans = False
    for ligne in layout.splitlines():
        brut = ligne.strip()
        if brut.startswith("plugin location="):
            dedans = True
        elif dedans and brut == "}":
            dedans = False
        elif dedans and brut:
            cles.add(brut.split(" ", 1)[0])
    return cles


def test_no_plugin_setting_uses_a_word_zellij_reserves(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Aucune clé passée au plugin n'est un mot que Zellij retire en silence."""
    from dsoxlab.services import workspace

    monkeypatch.delenv(immersive.VARIABLE_FICHIER_DISPOSITION, raising=False)
    plugin = tmp_path / "plugin.wasm"
    lab = immersive.construire_layout(
        tmp_path, "demo", None, SessionSpec(command=["bash"]), plugin=plugin, title="Un titre",
    )
    tableau = workspace._layout(plugin, tmp_path / "boite", "", "")
    cles = _cles_des_plugins(lab) | _cles_des_plugins(tableau)
    assert {"role", "lab", "lab_title"} <= cles, cles
    assert not cles & _CLES_RESERVEES_ZELLIJ, sorted(cles & _CLES_RESERVEES_ZELLIJ)
