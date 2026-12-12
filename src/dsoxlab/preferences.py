"""User-owned preferences; independent of catalogue context and OAuth storage."""
from __future__ import annotations

import json
import logging
import os
import tomllib
from dataclasses import dataclass
from pathlib import Path

from .i18n import _
from .utils.fichiers import ecrire_atomiquement

logger = logging.getLogger(__name__)

Value = str | int | bool


@dataclass(frozen=True)
class Setting:
    default: Value
    env: str
    choices: tuple[str, ...] = ()
    bounds: tuple[int, int] = (0, 0)


SETTINGS = {
    "logging.level": Setting("warning", "DSOXLAB_LOG", ("debug", "info", "warning", "error")),
    "ansible.verbosity": Setting(0, "DSOXLAB_ANSIBLE_VERBOSITY", bounds=(0, 3)),
    "logging.ansible_max_files": Setting(30, "DSOXLAB_ANSIBLE_MAX_FILES", bounds=(1, 200)),
    "logging.ansible_max_kib": Setting(1024, "DSOXLAB_ANSIBLE_MAX_KIB", bounds=(64, 4096)),
    # The language of the whole workstation (#482). `use --lang` stays the choice of one
    # catalog, and wins; DSOXLAB_LANG wins over both. Its own override variable, because
    # the workspace passes DSOXLAB_LANG to every process it starts.
    "interface.lang": Setting("auto", "DSOXLAB_INTERFACE_LANG", ("auto", "fr", "en")),
    "interface.mouse": Setting(True, "DSOXLAB_IMMERSIVE_MOUSE"),
    "interface.refresh_interval_seconds": Setting(60, "DSOXLAB_REFRESH_INTERVAL", bounds=(0, 3600)),
    "catalogs.check_updates": Setting(False, "DSOXLAB_CATALOG_CHECK_UPDATES"),
    "catalogs.check_interval_hours": Setting(24, "DSOXLAB_CATALOG_CHECK_INTERVAL", bounds=(1, 168)),
}


# Au-delà de ce nombre de valeurs, un entier se tape : une liste trop longue n'est plus un choix.
_CHOIX_MAX = 10


def choix(key: str) -> list[str]:
    """Les valeurs possibles d'un réglage à choix fermé, vide s'il se tape (#481)."""
    setting = SETTINGS[key]
    if type(setting.default) is bool:
        return ["true", "false"]
    if type(setting.default) is int:
        low, high = setting.bounds
        return [str(i) for i in range(low, high + 1)] if high - low < _CHOIX_MAX else []
    return list(setting.choices)


def chemin() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME")
    return (Path(base).expanduser() if base else Path.home() / ".config") / "dsoxlab" / "config.toml"


def _boolean(raw: object) -> bool | None:
    if isinstance(raw, bool):
        return raw
    if isinstance(raw, str):
        text = raw.strip().lower()
        if text in {"1", "true", "yes", "on", "oui"}:
            return True
        if text in {"0", "false", "no", "off", "non"}:
            return False
    return None


def _integer(raw: object, bounds: tuple[int, int]) -> int | None:
    if isinstance(raw, str) and raw.isascii() and raw.isdecimal() and len(raw) <= 10:
        raw = int(raw)
    if type(raw) is int and bounds[0] <= raw <= bounds[1]:
        return raw
    return None


def convertir(key: str, raw: object) -> Value:
    setting = SETTINGS.get(key)
    if setting is None:
        raise ValueError(_("prefs_unknown", setting=key))
    value: Value | None = None
    if type(setting.default) is bool:
        value = _boolean(raw)
    elif type(setting.default) is int:
        value = _integer(raw, setting.bounds)
    elif isinstance(raw, str) and raw.lower() in setting.choices:
        value = raw.lower()
    if value is None:
        raise ValueError(_("prefs_invalid", setting=key))
    return value


def _lire() -> dict[str, Value]:
    path = chemin()
    try:
        with path.open("rb") as stream:
            doc = tomllib.load(stream)
    except FileNotFoundError:
        return {}
    if type(doc.get("schema")) is not int or doc["schema"] != 1:
        raise ValueError(_("prefs_schema"))
    values = {}
    for group, fields in doc.items():
        if group == "schema":
            continue
        if not isinstance(fields, dict):
            raise ValueError(_("prefs_schema"))
        for field, raw in fields.items():
            key = f"{group}.{field}"
            # Unknown or ill-typed keys must not disappear during a write.
            if key not in SETTINGS or type(raw) is not type(SETTINGS[key].default):
                raise ValueError(_("prefs_invalid", setting=key))
            values[key] = convertir(key, raw)
    return values


def _lire_tolere() -> dict[str, Value]:
    try:
        return _lire()
    except (OSError, ValueError):
        logger.warning("User preferences unavailable; using defaults/environment")
        return {}


def _effective(key: str, values: dict[str, Value]) -> tuple[Value, str]:
    setting = SETTINGS[key]
    raw = os.environ.get(setting.env)
    if raw is not None:
        try:
            return convertir(key, raw), "environment"
        except ValueError:
            logger.warning("Invalid preference environment override: %s", setting.env)
    if key in values:
        return values[key], "user"
    return setting.default, "default"


def get(key: str) -> Value:
    if key not in SETTINGS:
        raise ValueError(_("prefs_unknown", setting=key))
    return _effective(key, _lire_tolere())[0]


def show() -> dict[str, dict[str, Value]]:
    values = _lire_tolere()
    return {key: {"value": value, "source": source, "environment": SETTINGS[key].env}
            for key in SETTINGS for value, source in [_effective(key, values)]}


def _ecrire(values: dict[str, Value]) -> None:
    # Only known sections/keys and scalar types; JSON strings/integers/booleans
    # are TOML-compatible here. No arbitrary TOML serialization.
    groups: dict[str, list[str]] = {}
    for key, value in sorted(values.items()):
        group, field = key.split(".")
        groups.setdefault(group, []).append(f"{field} = {json.dumps(value, ensure_ascii=False)}")
    lines = ["schema = 1"]
    for group, fields in groups.items():
        lines.extend(["", f"[{group}]", *fields])
    ecrire_atomiquement(chemin(), "\n".join(lines) + "\n", mode=0o600)


def set_value(key: str, raw: str) -> None:
    value = convertir(key, raw)
    values = _lire()
    values[key] = value
    _ecrire(values)


def reset(key: str) -> None:
    if key not in SETTINGS:
        raise ValueError(_("prefs_unknown", setting=key))
    values = _lire()
    values.pop(key, None)
    _ecrire(values)
