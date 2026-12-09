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
        result["settings"] = [
            {"key": key, **entry} for key, entry in prefs.show().items()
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


def command(action: str, item: str) -> list[str] | None:
    if action in {"doctor", "support"} and not item:
        return [action]
    if action in {"config_edit", "config_reset"}:
        prefs = preference_module()
        if prefs is not None and item in prefs.SETTINGS:
            return ["config", "set" if action == "config_edit" else "reset", item]
    if action == "show_log":
        traces = trace_module()
        if traces is not None and any(entry["id"] == item for entry in traces.list_traces()):
            return ["logs", "show", item]
    return None
