"""La langue se règle pour tout le poste, et donc depuis l'espace (#482).

`dsoxlab use --lang` choisit la langue d'un catalogue. Le réglage
`interface.lang` la choisit pour le poste : il passe après `DSOXLAB_LANG` et le
contexte du catalogue, et avant la locale du système.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from dsoxlab import i18n, preferences
from dsoxlab.services import workspace_admin


@pytest.fixture
def poste(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("LAB_HOME", str(tmp_path))
    monkeypatch.delenv("DSOXLAB_LANG", raising=False)
    monkeypatch.delenv("DSOXLAB_INTERFACE_LANG", raising=False)
    monkeypatch.setenv("LANG", "de_DE.UTF-8")
    return tmp_path


def test_the_language_is_a_setting_chosen_from_a_list(poste: Path) -> None:
    assert preferences.choix("interface.lang") == ["auto", "fr", "en"]
    rows = {row["key"]: row for row in workspace_admin.projection()["settings"]}
    assert rows["interface.lang"]["value"] == "auto"
    assert rows["interface.lang"]["choices"] == ["auto", "fr", "en"]


def test_the_setting_wins_over_the_system_locale(poste: Path) -> None:
    assert i18n.get_lang() == "de"
    preferences.set_value("interface.lang", "fr")
    assert i18n.get_lang() == "fr"
    assert i18n.langue_a_transmettre() == "fr"
    preferences.set_value("interface.lang", "auto")
    assert i18n.get_lang() == "de"


def test_the_catalog_choice_and_the_environment_win_over_the_setting(
    poste: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    preferences.set_value("interface.lang", "fr")
    (poste / ".dsoxlab-context.json").write_text(json.dumps({"lang": "en"}), encoding="utf-8")
    assert i18n.get_lang() == "en"
    (poste / ".dsoxlab-context.json").unlink()
    monkeypatch.setenv("DSOXLAB_LANG", "en")
    assert i18n.get_lang() == "en"


def test_an_unreadable_preference_file_never_breaks_the_language(poste: Path) -> None:
    fichier = preferences.chemin()
    fichier.parent.mkdir(parents=True)
    fichier.write_text("ceci n'est pas du TOML [", encoding="utf-8")
    assert i18n.get_lang() == "de"
