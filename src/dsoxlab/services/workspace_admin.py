"""Optional administrative projections shared with the diagnostics PR.

Keep the dashboard independently buildable; once the diagnostics engine is
present, use its exact preference and trace APIs rather than a second store.
Raw traces never enter this projection.
"""
from __future__ import annotations

import importlib
from types import ModuleType
from typing import Any


def _module(name: str) -> ModuleType | None:
    try:
        return importlib.import_module(name)
    except ModuleNotFoundError as exc:
        if exc.name != name:
            raise
        return None


def preference_module() -> ModuleType | None:
    return _module("dsoxlab.preferences")


def trace_module() -> ModuleType | None:
    return _module("dsoxlab.infra.ansible_traces")


def projection() -> dict[str, Any]:
    prefs = preference_module()
    traces = trace_module()
    result: dict[str, Any] = {"settings": None, "traces": None}
    if prefs is not None:
        choix = getattr(prefs, "choix", None)
        result["settings"] = [
            {"key": key, **entry, "choices": choix(key) if choix else []} for key, entry in prefs.show().items()
        ]
    if traces is not None:
        try:
            result["traces"] = traces.list_traces()
        except OSError:
            result["traces"] = None
    return result


def setting(key: str, fallback: str | int | bool) -> str | int | bool:
    prefs = preference_module()
    if prefs is None:
        return fallback
    value = prefs.get(key)
    return value if isinstance(value, type(fallback)) else fallback


def _config_command(action: str, item: str, value: str) -> list[str] | None:
    prefs = preference_module()
    if prefs is None or item not in prefs.SETTINGS:
        return None
    if not value:
        return ["config", "set" if action == "config_edit" else "reset", item]
    # A value chosen from the list (#481): only one of the listed values.
    if action != "config_edit" or value not in prefs.choix(item):
        return None
    return ["config", "set", "--", item, value]


def command(action: str, item: str, value: str = "") -> list[str] | None:
    if action in {"config_edit", "config_reset"}:
        return _config_command(action, item, value)
    if value:
        return None
    if action in {"doctor", "support"} and not item:
        return [action]
    if action == "show_log":
        traces = trace_module()
        if traces is not None and any(entry["id"] == item for entry in traces.list_traces()):
            return ["logs", "show", item]
    return None
