"""La config Zellij de l'espace immersif : F9, souris, écrans d'accueil, console WSL.

Chaque test lit la configuration produite, jamais un rendu de terminal.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from dsoxlab.runtimes.base import SessionSpec
from dsoxlab.services import immersive


def _spec(**kw: object) -> SessionSpec:
    return SessionSpec(command=["ssh", "-F", "/x/ssh_config", "cible.lab"], cwd=Path("/lab"), **kw)  # type: ignore[arg-type]


def test_f9_ouvre_un_terminal_flottant_avec_la_meme_session() -> None:
    config = immersive.construire_config(_spec(), Path("/racine"))

    assert 'bind "F9" { Run "ssh" "-F" "/x/ssh_config" "cible.lab" {' in config
    assert "floating true;" in config
    assert 'cwd "/lab";' in config
    assert '}; }' in config, "Zellij exige un `;` après le bloc Run"


def test_f9_garde_l_environnement_de_la_session() -> None:
    config = immersive.construire_config(_spec(env={"KUBECONFIG": "/k"}), Path("/racine"))

    assert 'Run "env" "KUBECONFIG=/k" "ssh"' in config


def test_f9_refuse_un_argument_avec_un_retour_a_la_ligne() -> None:
    mauvais = SessionSpec(command=["bash", "-c", "a\nb"], cwd=Path("/lab"))

    with pytest.raises(ValueError):
        immersive.construire_config(mauvais, Path("/racine"))


def test_les_touches_de_base_restent_et_le_reste_est_efface() -> None:
    config = immersive.construire_config(_spec(), Path("/racine"))

    assert "keybinds clear-defaults=true" in config
    for touche in ('"F6" { SwitchFocus; }', '"F7" { MoveFocus "Up"; }',
                   '"F8" { MoveFocus "Down"; }', '"F10" "Alt q" { Quit; }'):
        assert touche in config


def test_aucun_ecran_d_accueil_ne_vole_le_focus() -> None:
    """Zellij 0.46 ouvre un écran d'installation au premier démarrage : avec les
    touches par défaut effacées, l'apprenant ne pouvait plus le fermer."""
    config = immersive.construire_config(_spec(), Path("/racine"))

    assert "show_setup_screen false" in config
    assert "show_release_notes false" in config
    assert "show_startup_tips false" in config


@pytest.mark.parametrize("valeur", ["0", "false", "non", "off", "OFF", " no "])
def test_la_souris_se_coupe_par_la_variable(monkeypatch: pytest.MonkeyPatch, valeur: str) -> None:
    monkeypatch.setenv(immersive.VARIABLE_SOURIS, valeur)

    assert immersive.construire_config(_spec(), Path("/r")).startswith("mouse_mode false\n")


@pytest.mark.parametrize("valeur", [None, "", "1", "true", "oui"])
def test_la_souris_reste_active_par_defaut(monkeypatch: pytest.MonkeyPatch, valeur: str | None) -> None:
    if valeur is None:
        monkeypatch.delenv(immersive.VARIABLE_SOURIS, raising=False)
    else:
        monkeypatch.setenv(immersive.VARIABLE_SOURIS, valeur)

    assert immersive.construire_config(_spec(), Path("/r")).startswith("mouse_mode true\n")


def test_le_menu_du_clic_droit_de_zellij_046_est_coupe() -> None:
    # Zellij 0.46 ouvre un menu au clic droit ; la 0.45.1 n'en a pas et ignore l'option.
    assert "\ncontext_menu_enabled false\n" in immersive.construire_config(_spec(), Path("/r"))


def test_le_focus_suit_la_souris_quand_elle_est_active(monkeypatch: pytest.MonkeyPatch) -> None:
    # Sans cela, un collage part dans le pane qui avait le focus (souvent le cours), et non
    # dans le terminal survolé : mesuré sur Zellij 0.45.1.
    monkeypatch.delenv(immersive.VARIABLE_SOURIS, raising=False)
    assert "\nfocus_follows_mouse true\n" in immersive.construire_config(_spec(), Path("/r"))
    monkeypatch.setenv(immersive.VARIABLE_SOURIS, "0")
    assert "\nfocus_follows_mouse false\n" in immersive.construire_config(_spec(), Path("/r"))


def _wsl(monkeypatch: pytest.MonkeyPatch, *, wsl: bool, terminal_windows: bool) -> None:
    monkeypatch.delenv("WSL_DISTRO_NAME", raising=False)
    monkeypatch.delenv("WT_SESSION", raising=False)
    if wsl:
        monkeypatch.setenv("WSL_DISTRO_NAME", "Ubuntu")
    if terminal_windows:
        monkeypatch.setenv("WT_SESSION", "abc")


def test_wsl_sans_terminal_windows_est_signale(monkeypatch: pytest.MonkeyPatch) -> None:
    _wsl(monkeypatch, wsl=True, terminal_windows=False)

    assert immersive.console_windows_limitee() is True


def test_wsl_dans_le_terminal_windows_n_est_pas_signale(monkeypatch: pytest.MonkeyPatch) -> None:
    _wsl(monkeypatch, wsl=True, terminal_windows=True)

    assert immersive.console_windows_limitee() is False


def test_hors_wsl_rien_n_est_signale(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    _wsl(monkeypatch, wsl=False, terminal_windows=False)
    monkeypatch.setattr(immersive, "Path", lambda *_a: tmp_path / "absent")

    assert immersive.console_windows_limitee() is False


def test_le_profil_de_l_espace_revient_au_tableau_de_bord_et_n_a_pas_de_f9() -> None:
    """Le profil est construit, pas obtenu en réécrivant le texte d'un autre : il ne peut pas dériver."""
    espace = immersive.construire_config(_spec(), Path("/racine"), espace=True)

    assert 'bind "F10" { MessagePlugin { name "dsoxlab_quit"; }; }' in espace  # #479
    assert 'bind "Alt q" "F2" { GoToTab 1; }' in espace
    assert 'bind "Alt w" { CloseTab; }' in espace
    # Ni F9 (un terminal pour UN lab) ni l'ancienne liaison où Alt+q quitte.
    assert 'bind "F9"' not in espace
    assert '"F10" "Alt q"' not in espace


def test_le_profil_du_lab_garde_f9_et_alt_q_quitte() -> None:
    lab = immersive.construire_config(_spec(), Path("/racine"))

    assert 'bind "F9"' in lab
    assert 'bind "F10" "Alt q" { Quit; }' in lab
    assert "GoToTab" not in lab and "CloseTab" not in lab
