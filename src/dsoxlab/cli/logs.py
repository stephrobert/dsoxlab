"""Local Ansible diagnostic traces. No automatic upload or raw machine output."""
from __future__ import annotations

from typing import Annotated

import typer

from ..exit_codes import ExitCode
from ..i18n import _
from ..infra import ansible_traces
from ..reporting import error, machine
from ._socle import _I18nGroup, app

logs_app = typer.Typer(name="logs", help=_("cmd_logs_help"), no_args_is_help=True, cls=_I18nGroup)
app.add_typer(logs_app, name="logs")


@logs_app.command("list", help=_("cmd_logs_list"))
def list_logs(as_json: Annotated[bool, typer.Option("--json", help=_("opt_json"))] = False) -> None:
    try:
        entries = ansible_traces.list_traces()
    except OSError:
        error(_("logs_unavailable"))
        raise typer.Exit(ExitCode.IMPOSSIBLE) from None
    if as_json:
        machine.emit({"traces": entries})
        return
    for entry in entries:
        typer.echo(f"{entry['modified']}  {entry['size']} B  {entry['id']}")


@logs_app.command("show", help=_("cmd_logs_show"))
def show(
    trace_id: str,
    lines: Annotated[int, typer.Option("--lines", min=1, max=2000)] = 100,
) -> None:
    try:
        body = ansible_traces.read_trace(trace_id, lines=lines)
    except (OSError, ValueError):
        error(_("logs_unavailable"))
        raise typer.Exit(ExitCode.IMPOSSIBLE) from None
    typer.echo(_("logs_sensitive"), err=True)
    typer.echo(body)
