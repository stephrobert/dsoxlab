"""The optional graphical entry point, using the same installed WASM as labs."""
from __future__ import annotations

import typer

from ..exit_codes import ExitCode
from ..i18n import _
from ..reporting.console import error
from ..services import workspace
from ._socle import app


@app.command("tui", help=_("cmd_tui_help"))
def tui() -> None:
    try:
        workspace.ouvrir()
    except KeyboardInterrupt:
        raise typer.Exit(ExitCode.INTERROMPU) from None
    except (RuntimeError, OSError, ValueError) as exc:
        error(str(exc))
        raise typer.Exit(2) from None
