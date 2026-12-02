#!/usr/bin/env python3
"""Refuse de pousser un tag de version sans test de livraison vert sur son commit.

Le verrou qui compte est côté GitHub : le job « delivery-test » du workflow
Release exige le statut `dsoxlab/livraison` sur le commit tagué. Ce garde-ci
arrive plus tôt, sur le poste : sans lui, un tag poussé trop tôt reste sur
GitHub avec un workflow rouge, et il faut le supprimer des deux côtés.

**Pourquoi un hook `pre-push.legacy` et pas un hook de `.pre-commit-config.yaml`.**
Mesuré dans pre-commit (`hook_impl._pre_push_ns`) : quand le commit poussé
existe déjà sur le remote, pre-commit ne trouve rien de nouveau et ne lance
**aucun** hook. C'est exactement le cas d'un tag posé sur `main` fusionné : un
hook déclaré dans la configuration ne verrait jamais le tag. pre-commit lance
en revanche toujours `pre-push.legacy` d'abord, et rend son code de sortie.

Usage :
    python3 scripts/garde-tag.py --installer   # une fois par clone
    (ensuite, git l'appelle à chaque push)

Le hook reçoit sur son entrée standard une ligne par référence poussée :
``<réf locale> <sha local> <réf distante> <sha distant>``.
"""

from __future__ import annotations

import importlib.util
import os
import re
import subprocess
import sys
from pathlib import Path
from types import ModuleType

RACINE = Path(__file__).resolve().parent.parent
TAG_DE_VERSION = re.compile(r"^refs/tags/v(\d+\.\d+\.\d+)$")
ZERO = "0" * 40

HOOK = """#!/bin/sh
# Posé par scripts/garde-tag.py --installer : un tag de version ne part pas
# sans test de livraison vert sur son commit. pre-commit le lance en premier.
exec python3 "$(git rev-parse --show-toplevel)/scripts/garde-tag.py" "$@"
"""


def _check_release() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "check_release", RACINE / "scripts" / "check-release.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def tags_pousses(entree: str) -> list[tuple[str, str]]:
    """Les (version, sha local) des tags de version créés ou déplacés par ce push."""
    trouves = []
    for ligne in entree.splitlines():
        morceaux = ligne.split()
        if len(morceaux) != 4:
            continue
        _, sha_local, ref_distante, _ = morceaux
        correspondance = TAG_DE_VERSION.match(ref_distante)
        if correspondance and sha_local != ZERO:
            trouves.append((correspondance.group(1), sha_local))
    return trouves


def commit_du_tag(sha: str) -> str:
    """Le commit que désigne un tag, annoté ou léger."""
    return subprocess.run(
        ["git", "-C", str(RACINE), "rev-parse", f"{sha}^{{commit}}"],
        capture_output=True, text=True, check=True,
    ).stdout.strip()


def verifier(entree: str) -> int:
    tags = tags_pousses(entree)
    if not tags:
        return 0
    cr = _check_release()
    refus = 0
    for version, sha in tags:
        commit = commit_du_tag(sha)
        print(f"\nTest de livraison exigé pour v{version} ({commit[:12]}) :")
        rapport = cr.Rapport()
        cr._verifier_livraison(rapport, version, commit)
        if rapport.echecs:
            refus += 1
    if refus:
        print(
            "\nTag refusé : joue « python3 scripts/e2e-livraison.py » sur ce commit, "
            "puis repousse le tag.\n"
        )
        return 1
    return 0


def installer() -> int:
    commun = subprocess.run(
        ["git", "-C", str(RACINE), "rev-parse", "--git-common-dir"],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    hooks = (RACINE / commun).resolve() / "hooks"
    hooks.mkdir(parents=True, exist_ok=True)
    cible = hooks / "pre-push.legacy"
    cible.write_text(HOOK, encoding="utf-8")
    cible.chmod(0o755)
    print(f"Garde posé : {cible}")
    if not (hooks / "pre-push").is_file():
        print("Attention : aucun hook pre-push. Lance « pre-commit install » : c'est lui "
              "qui appelle pre-push.legacy.")
    return 0


def main() -> int:
    if "--installer" in sys.argv:
        return installer()
    # Appelé par git : $1 = nom du remote, $2 = son URL, les refs sur stdin.
    os.environ.setdefault("NO_COLOR", "1")
    return verifier(sys.stdin.read())


if __name__ == "__main__":
    sys.exit(main())
