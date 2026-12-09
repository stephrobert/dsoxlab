"""Point d'entrée CLI — dsoxlab.

Usage:
    dsoxlab use linux/l1
    dsoxlab list-labs
    dsoxlab show <id>
    dsoxlab run <id>
    dsoxlab check <id>
    dsoxlab reset <id>
    dsoxlab clean <id>
    dsoxlab validate-structure
    dsoxlab doctor
    dsoxlab quit

Convention de ce module : un ``except`` qui a déjà rendu la cause en une phrase
traduite (``error(...)``) sort par ``raise typer.Exit(n) from None``. Le ``from
None`` n'est pas un raccourci, c'est l'affirmation que la cause a été dite à
l'utilisateur, et qu'un chaînage d'exceptions n'ajouterait qu'une trace Python
au-dessus d'un message déjà écrit pour lui. Partout ailleurs, on chaîne.
"""

from __future__ import annotations

import logging
from typing import Annotated

import typer

from ..config import (
    read_context,
)
from ..i18n import _
from ..models.hint import HintFile
from ..reporting import (
    error,
    info,
    machine,
    print_hint,
)
from ..sessions.store import (
    hints_cost_total,
    next_hint_index,
    record_hint,
)
from ._commun import (
    LabHomeOption,
    _complete_lab_id,
    _lab,
    _lang,
    _root,
)
from ._socle import app

logger = logging.getLogger(__name__)



def _document_indice(
    lab_id: str, state: str, *, position: int = 0, total: int = 0, cost: int = 0,
    spent: int = 0, text: str | None = None,
) -> dict[str, object]:
    """Le document d'un indice, version 1 : ce qu'un lecteur affiche et confirme.

    `state` dit ce qui s'est passé : `available` (rien n'est facturé, le coût est
    annoncé), `revealed` (facturé, `text` porte l'indice), `all_used`, `none` (le
    lab n'a aucun indice) ou `not_exercise` (aucune note à défendre).
    """
    document: dict[str, object] = {
        "schema": 1, "kind": "hint", "lab": lab_id, "state": state,
        "position": position, "total": total, "cost": cost, "spent": spent,
    }
    if text is not None:
        document["text"] = text
    return document


@app.command("hint", help=_("cmd_hint_help"))
def hint(
    lab_id: Annotated[str | None, typer.Argument(help=_("cmd_hint_arg"), autocompletion=_complete_lab_id)] = None,
    lab_home: LabHomeOption = None,
    as_json: Annotated[bool, typer.Option("--json", help=_("opt_hint_json"))] = False,
    info_only: Annotated[bool, typer.Option("--info", help=_("opt_hint_info"))] = False,
) -> None:
    root = _root(lab_home)
    lang = _lang(root)
    ctx = read_context(root)
    effective_id = lab_id or ctx.active_lab
    if not effective_id:
        error(_("no_active_lab"))
        raise typer.Exit(1)
    try:
        lab = _lab(root, effective_id, lang)
    except ValueError as exc:
        error(str(exc))
        raise typer.Exit(1) from None

    if info_only and not as_json:
        # `--info` ne facture rien et n'a de sens que pour un lecteur : il
        # annonce le coût avant que l'apprenant ne confirme.
        error(_("hint_info_sans_json"))
        raise typer.Exit(2)

    if not lab.is_exercise:
        if as_json:
            machine.emit(_document_indice(effective_id, "not_exercise"))
            return
        # Un indice aide quelqu'un à trouver. Ici personne ne cherche : les
        # tests défendent un guide publié, et un rouge accuse ce guide. Le
        # dire, plutôt que de facturer un indice contre une note qui n'existe
        # pas.
        info(_("hint_sans_objet"))
        return

    hint_file = HintFile.load(lab.path / "challenge")
    if not hint_file.hints:
        if as_json:
            machine.emit(_document_indice(effective_id, "none"))
            return
        info(_("no_hints"))
        return

    idx = next_hint_index(root, effective_id)
    total = len(hint_file.hints)
    if idx >= total:
        if as_json:
            machine.emit(_document_indice(
                effective_id, "all_used", total=total, spent=hints_cost_total(root, effective_id),
            ))
            return
        info(_("all_hints_used", count=total, total=total))
        return

    current = hint_file.hints[idx]
    if info_only:
        machine.emit(_document_indice(
            effective_id, "available", position=idx + 1, total=total, cost=current.cost,
            spent=hints_cost_total(root, effective_id),
        ))
        return
    record_hint(root, effective_id, idx, current.cost)
    total_cost = hints_cost_total(root, effective_id)
    if as_json:
        machine.emit(_document_indice(
            effective_id, "revealed", position=idx + 1, total=total, cost=current.cost,
            spent=total_cost, text=current.text(_lang(root)),
        ))
        return
    print_hint(
        idx, len(hint_file.hints),
        current.text(_lang(root)),
        current.cost, total_cost,
    )


# ── check helpers ─────────────────────────────────────────────────────────────









# ── check ─────────────────────────────────────────────────────────────────────
