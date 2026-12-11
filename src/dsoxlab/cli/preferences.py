"""Read and edit only supported user preferences; never expose OAuth tokens."""
from __future__ import annotations

from typing import Annotated

import typer

from .. import preferences
from ..exit_codes import ExitCode
from ..i18n import _
from ..reporting import error, machine
from ..security.terminal import texte_affichable
from ._socle import _I18nGroup, app

config_app = typer.Typer(name="config", help=_("cmd_config_help"),
                         no_args_is_help=True, cls=_I18nGroup)
app.add_typer(config_app, name="config")


@config_app.command("show", help=_("cmd_config_show"))
def show(as_json: Annotated[bool, typer.Option("--json", help=_("opt_json"))] = False) -> None:
    values = preferences.show()
    if as_json:
        machine.emit({"path": str(preferences.chemin()), "settings": values})
        return
    typer.echo(str(preferences.chemin()))
    for key, entry in values.items():
        typer.echo(f"{key} = {entry['value']} ({entry['source']})")


@config_app.command("get", help=_("cmd_config_get"))
def get(key: str) -> None:
    try:
        typer.echo(preferences.get(key))
    except ValueError as exc:
        error(texte_affichable(str(exc)))
        raise typer.Exit(ExitCode.IMPOSSIBLE) from None


@config_app.command("set", help=_("cmd_config_set"))
def set_value(key: str, value: str) -> None:
    try:
        preferences.set_value(key, value)
    except (OSError, ValueError) as exc:
        error(texte_affichable(str(exc)))
        raise typer.Exit(ExitCode.IMPOSSIBLE) from None
    typer.echo(_("prefs_saved"))


@config_app.command("reset", help=_("cmd_config_reset"))
def reset(key: str) -> None:
    try:
        preferences.reset(key)
    except (OSError, ValueError) as exc:
        error(texte_affichable(str(exc)))
        raise typer.Exit(ExitCode.IMPOSSIBLE) from None
    typer.echo(_("prefs_saved"))
