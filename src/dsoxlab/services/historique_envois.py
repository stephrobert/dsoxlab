"""Historique des envois vers le portail, gardé sur la machine.

Un fichier par dépôt : ``~/.local/state/dsoxlab/<repo-id>/envois.jsonl``, une
ligne JSON par tentative d'envoi (réussie, sans rien à écrire, ou refusée).
Ce n'est qu'un journal de consultation : le compte reste la référence.

Rien de secret n'y entre : ni jeton, ni identité, ni contenu des preuves. Seuls
des compteurs, une date, le nom d'hôte du portail et le code d'erreur renvoyé.
Le fichier est en 0600 et plafonné aux ``PLAFOND`` dernières lignes.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ..utils.fichiers import ecrire_atomiquement

PLAFOND = 200
FICHIER = "envois.jsonl"
_ISSUES = frozenset({"written", "current", "failed"})


def chemin(repo_id: str) -> Path:
    from ..config import xdg_state_home

    return xdg_state_home() / "dsoxlab" / repo_id / FICHIER


def _entier(valeur: Any) -> int:
    return valeur if type(valeur) is int and valeur >= 0 else 0


def _ligne(brut: str) -> dict[str, Any] | None:
    try:
        doc = json.loads(brut)
    except ValueError:
        return None
    if not isinstance(doc, dict) or doc.get("outcome") not in _ISSUES or not isinstance(doc.get("at"), str):
        return None
    return {
        "at": doc["at"][:32], "outcome": doc["outcome"],
        "added": _entier(doc.get("added")), "duplicates": _entier(doc.get("duplicates")),
        "excluded": _entier(doc.get("excluded")), "total": _entier(doc.get("total")),
        "revision": _entier(doc.get("revision")),
        "portal": str(doc.get("portal") or "")[:253],
        "error": str(doc["error"])[:64] if doc.get("error") else None,
    }


def lire(repo_id: str, limite: int = 20) -> list[dict[str, Any]]:
    """Les derniers envois, le plus récent en premier. Une ligne illisible est ignorée."""
    try:
        lignes = chemin(repo_id).read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return []
    valides = [e for e in (_ligne(brut) for brut in lignes) if e is not None]
    return list(reversed(valides[-max(limite, 0):])) if limite else []


def enregistrer(repo_id: str, *, outcome: str, portal: str = "", added: int = 0,
                duplicates: int = 0, excluded: int = 0, total: int = 0,
                revision: int = 0, error: str | None = None) -> None:
    """Ajoute une ligne. Un échec d'écriture ne doit jamais changer le résultat d'un envoi."""
    entree = {
        "at": datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S"), "outcome": outcome,
        "added": added, "duplicates": duplicates, "excluded": excluded,
        "total": total, "revision": revision, "portal": portal, "error": error,
    }
    try:
        cible = chemin(repo_id)
        anciennes = cible.read_text(encoding="utf-8").splitlines() if cible.is_file() else []
        gardees = [*anciennes, json.dumps(entree, ensure_ascii=False)][-PLAFOND:]
        ecrire_atomiquement(cible, "\n".join(gardees) + "\n", mode=0o600)
    except (OSError, UnicodeDecodeError):
        return
