"""The optional graphical entry point, using the same installed WASM as labs."""
from __future__ import annotations

import typer

from ..i18n import _
from ..reporting.console import error
from ..services import workspace
from ._socle import app


@app.command("tui", help=_("cmd_tui_help"))
def tui() -> None:
    try:
        workspace.ouvrir()
    except KeyboardInterrupt:
        raise typer.Exit(130) from None
    except (RuntimeError, OSError, ValueError) as exc:
        error(str(exc))
        raise typer.Exit(2) from None
