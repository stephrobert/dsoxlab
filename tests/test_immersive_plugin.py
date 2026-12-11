"""The WASM workspace is explicit; the ordinary immersive layout stays available."""

import json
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
    assert layout.count('pane size=1 borderless=true') == 1  # footer
    # La barre au-dessus du terminal prend deux lignes : sur une seule, Zellij la couvrait
    # de la bordure du terminal et elle n'était jamais visible.
    assert layout.count('pane size=2 borderless=true') == 1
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
    assert layout.count("pane size=1 borderless=true") == 2  # footer and header
    assert layout.count("pane size=2 borderless=true") == 1  # paste bar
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


def _champ_de_la_barre(layout: str, cle: str) -> str:
    """La valeur d'un champ de la barre au-dessus du terminal, décodée du KDL."""
    bloc = layout[layout.index('role "pastebar"'):]
    ligne = next(line for line in bloc.splitlines() if line.strip().startswith(f"{cle} "))
    return str(json.loads(ligne.strip()[len(cle) + 1:]))


def test_la_barre_porte_la_session_que_le_bouton_scinder_rouvre(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """« Scinder » rouvre la MÊME session dessous : même argv (env compris), même dossier."""
    monkeypatch.delenv(immersive.VARIABLE_LAYOUT, raising=False)
    travail = tmp_path / "challenge" / "work"
    spec = SessionSpec(command=["ssh", "-F", "ssh_config", "web1.lab"], cwd=travail,
                       env={"DSOXLAB_LAB_SESSION": "demo"})
    layout = immersive.construire_layout(tmp_path, "demo", "web", spec, plugin=tmp_path / "plugin.wasm")
    argv = json.loads(_champ_de_la_barre(layout, "split_cmd"))
    assert argv == ["env", "DSOXLAB_LAB_SESSION=demo", "ssh", "-F", "ssh_config", "web1.lab"]
    assert _champ_de_la_barre(layout, "split_cwd") == str(travail)
    # Sans dossier propre, la session part de la racine du dépôt, comme le terminal du lab.
    layout = immersive.construire_layout(tmp_path, "demo", None, SessionSpec(command=["bash"]),
                                         plugin=tmp_path / "plugin.wasm")
    assert _champ_de_la_barre(layout, "split_cwd") == str(tmp_path)


def test_l_en_tete_connait_son_plugin_pour_ouvrir_l_aide(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Le bouton « ? Aide » rouvre le même plugin en pane flottant : l'en-tête reçoit son adresse."""
    monkeypatch.delenv(immersive.VARIABLE_LAYOUT, raising=False)
    plugin = tmp_path / "plugin.wasm"
    layout = immersive.construire_layout(tmp_path, "demo", None, SessionSpec(command=["bash"]), plugin=plugin)
    entete = layout[layout.index('role "header"'):layout.index("}", layout.index('role "header"'))]
    assert f'self_url "file:{plugin}"' in entete
    from dsoxlab import __version__

    assert f'version "{__version__}"' in entete
    # Seul l'en-tête la reçoit : la barre du bas et le lecteur n'ouvrent pas l'aide flottante.
    assert layout.count("self_url") == 1


def test_une_session_au_caractere_de_controle_est_refusee_dans_la_barre(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv(immersive.VARIABLE_LAYOUT, raising=False)
    with pytest.raises(ValueError):
        immersive.construire_layout(tmp_path, "demo", None, SessionSpec(command=["bash", "a\nb"]),
                                    plugin=tmp_path / "plugin.wasm")


def test_le_titre_du_terminal_ne_repete_pas_les_raccourcis_de_la_barre_du_bas(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Avec la barre du bas, le titre dit seulement ce qu'est le terminal ; sans elle, il garde F10."""
    monkeypatch.delenv(immersive.VARIABLE_LAYOUT, raising=False)
    spec = SessionSpec(command=["bash"])
    nom = "Terminal local - F6 colonne / F7 F8 panneau / F10 quitter"
    avec_barre = immersive.construire_layout(tmp_path, "demo", None, spec, plugin=tmp_path / "p.wasm",
                                             primary_name=nom)
    assert 'pane name="Terminal local"' in avec_barre
    assert "F10" not in avec_barre.split('role "footer"')[0].split('role "pastebar"')[1]
    sans_plugin = immersive.construire_layout(tmp_path, "demo", None, spec, primary_name=nom)
    assert f'pane name="{nom}"' in sans_plugin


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
