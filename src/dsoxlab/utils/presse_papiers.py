"""Lire le presse-papiers du poste, pour les invites qui attendent un collage.

Un collage au clavier n'arrive pas toujours dans le bon panneau d'une session
Zellij, et un plugin ne peut pas lire le presse-papiers du système. Une invite
qui attend un texte copié ailleurs (le code de connexion du portail) le lit donc
elle-même, par l'outil que le poste fournit.

Seules des commandes fixes et connues sont lancées, sans shell. En session SSH,
le presse-papiers lisible serait celui de la machine distante, pas celui de
l'apprenant : rien n'est lu.
"""

from __future__ import annotations

import os
import shutil
import sys

from .shell import run_command

#: Au-delà, ce n'est pas un code ni une adresse de retour : on ne le prend pas.
TAILLE_MAX = 8192


def commande_de_lecture() -> list[str] | None:
    """La commande qui lit le presse-papiers ici, ou None s'il n'y en a pas."""
    if any(os.environ.get(cle) for cle in ("SSH_CONNECTION", "SSH_CLIENT", "SSH_TTY")):
        return None
    if os.environ.get("WSL_DISTRO_NAME") and shutil.which("powershell.exe"):
        return ["powershell.exe", "-NoProfile", "-Command", "Get-Clipboard"]
    if os.environ.get("WAYLAND_DISPLAY") and shutil.which("wl-paste"):
        return ["wl-paste", "--no-newline"]
    if os.environ.get("DISPLAY") and shutil.which("xclip"):
        return ["xclip", "-selection", "clipboard", "-o"]
    if os.environ.get("DISPLAY") and shutil.which("xsel"):
        return ["xsel", "--clipboard", "--output"]
    if sys.platform == "darwin" and shutil.which("pbpaste"):
        return ["pbpaste"]
    return None


def lire() -> str | None:
    """Le texte du presse-papiers, sans blancs autour ; None si rien n'est lisible."""
    commande = commande_de_lecture()
    if commande is None:
        return None
    resultat = run_command(commande, timeout=5, check=False)
    texte = resultat.stdout.strip() if resultat.ok else ""
    if not texte or len(texte) > TAILLE_MAX:
        return None
    return texte
