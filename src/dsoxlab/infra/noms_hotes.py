"""Les noms des machines dans ``/etc/hosts``, pour tous les outils du poste (issue #535).

Le fragment ``~/.ssh/config.d/<repo-id>.conf`` ne sert que ``ssh``. Sur un poste
équipé par dsoxlab seul, ``curl -I http://web1.lab`` répondait donc « Could not
resolve host » pendant que ``ssh web1.lab`` marchait, et un lab qui fait vérifier
un service web depuis le poste donnait une erreur de résolution au lieu de
l'erreur que le cours attend.

dsoxlab tient un bloc balisé par catalogue, avec le cycle de vie du fragment
SSH : réécrit à chaque ``provision``, retiré au ``destroy``. Le fichier
appartient à root : on l'écrit directement s'il est inscriptible, sinon par
``sudo tee``, qui réécrit le fichier en place (un ``/etc/hosts`` monté dans un
conteneur ne se remplace pas par renommage). Hors terminal, ``sudo -n`` : un
mot de passe demandé sans terminal pendrait la commande.

Le module ne connaît aucun domaine : il écrit les adresses que l'inventaire
porte, sous les noms que le ``meta.yml`` déclare.
"""

from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..models.repo import RepoMetadata

#: Le fichier tenu. Redirigé vers un fichier jetable par ``tests/conftest.py``.
FICHIER_HOSTS = Path("/etc/hosts")

#: Délai donné à ``sudo`` : la saisie d'un mot de passe compris.
_DELAI_SUDO = 120


@dataclass(frozen=True)
class ResultatHosts:
    """Ce qu'une écriture ou un retrait a fait du fichier."""

    modifie: bool = False
    erreur: str | None = None
    conflits: list[str] = field(default_factory=list)


def _balises(repo_id: str) -> tuple[str, str]:
    return f"# BEGIN dsoxlab {repo_id}", f"# END dsoxlab {repo_id}"


def entrees_depuis_inventaire(inventory: dict[str, Any]) -> list[tuple[str, str]]:
    """Les couples (adresse, nom) de l'inventaire, triés par nom, sans hôte muet."""
    hotes = (
        inventory.get("all", {}).get("children", {}).get("labenv", {}).get("hosts", {})
    )
    entrees = [
        (str(vars_.get("ansible_host", "")).strip(), str(nom))
        for nom, vars_ in hotes.items()
    ]
    return sorted(((ip, nom) for ip, nom in entrees if ip), key=lambda e: e[1])


def _sans_bloc(lignes: list[str], repo_id: str) -> tuple[list[str], list[str]]:
    """Sépare les lignes hors du bloc de ce catalogue de celles du bloc."""
    debut, fin = _balises(repo_id)
    dehors: list[str] = []
    dedans: list[str] = []
    dans_le_bloc = False
    for ligne in lignes:
        propre = ligne.strip()
        if propre == debut:
            dans_le_bloc = True
            continue
        if dans_le_bloc and propre == fin:
            dans_le_bloc = False
            continue
        (dedans if dans_le_bloc else dehors).append(ligne)
    return dehors, dedans


def contenu_hosts(actuel: str, repo_id: str, entrees: list[tuple[str, str]]) -> str:
    """Le fichier avec le bloc de ce catalogue remplacé, ou retiré si ``entrees`` est vide.

    Le reste du fichier est rendu tel quel. Le bloc va en fin de fichier.
    """
    dehors, _ = _sans_bloc(actuel.splitlines(), repo_id)
    texte = "\n".join(dehors)
    if texte and not texte.endswith("\n"):
        texte += "\n"
    if not entrees:
        return texte
    debut, fin = _balises(repo_id)
    bloc = [debut, *(f"{ip} {nom}" for ip, nom in entrees), fin]
    return texte + "\n".join(bloc) + "\n"


def noms_en_conflit(actuel: str, repo_id: str, entrees: list[tuple[str, str]]) -> list[str]:
    """Les noms qu'une ligne hors de notre bloc associe à une autre adresse.

    La première ligne qui nomme un hôte l'emporte : notre bloc, posé en fin de
    fichier, serait masqué. Mieux vaut le dire que laisser ``curl`` viser une
    adresse morte.
    """
    attendues = {nom: ip for ip, nom in entrees}
    dehors, _ = _sans_bloc(actuel.splitlines(), repo_id)
    conflits: list[str] = []
    for ligne in dehors:
        champs = ligne.split("#", 1)[0].split()
        if len(champs) < 2:
            continue
        ip, noms = champs[0], champs[1:]
        for nom in noms:
            if nom in attendues and attendues[nom] != ip and nom not in conflits:
                conflits.append(nom)
    return sorted(conflits)


def _interactif() -> bool:
    try:
        return os.isatty(0) and os.isatty(2)
    except OSError:
        return False


def _par_sudo(cmd: list[str], contenu: str) -> str | None:
    """Joue ``cmd`` avec ``contenu`` sur l'entrée. Rend le message d'erreur, ou None."""
    try:
        fini = subprocess.run(
            cmd, input=contenu, text=True, stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE, timeout=_DELAI_SUDO, check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return str(exc)
    if fini.returncode != 0:
        return (fini.stderr or "").strip() or f"exit {fini.returncode}"
    return None


def _remplacer(contenu: str, *, interactif: bool) -> str | None:
    """Réécrit le fichier en place. Rend le message d'erreur, ou None."""
    if os.access(FICHIER_HOSTS, os.W_OK):
        try:
            with FICHIER_HOSTS.open("w", encoding="utf-8") as fichier:
                fichier.write(contenu)
        except OSError as exc:
            return str(exc)
        return None
    sudo = ["sudo", "tee"] if interactif else ["sudo", "-n", "tee"]
    return _par_sudo([*sudo, str(FICHIER_HOSTS)], contenu)


def _appliquer(
    repo_meta: RepoMetadata, entrees: list[tuple[str, str]], interactif: bool | None
) -> ResultatHosts:
    try:
        actuel = FICHIER_HOSTS.read_text(encoding="utf-8")
    except FileNotFoundError:
        actuel = ""
    except OSError as exc:
        return ResultatHosts(erreur=str(exc))
    conflits = noms_en_conflit(actuel, repo_meta.id, entrees)
    nouveau = contenu_hosts(actuel, repo_meta.id, entrees)
    if nouveau == actuel:
        return ResultatHosts(conflits=conflits)
    erreur = _remplacer(
        nouveau, interactif=_interactif() if interactif is None else interactif
    )
    return ResultatHosts(modifie=erreur is None, erreur=erreur, conflits=conflits)


def ecrire_noms(
    inventory: dict[str, Any], repo_meta: RepoMetadata, *, interactif: bool | None = None
) -> ResultatHosts:
    """Pose ou met à jour le bloc de ce catalogue avec les adresses de l'inventaire."""
    return _appliquer(repo_meta, entrees_depuis_inventaire(inventory), interactif)


def retirer_noms(repo_meta: RepoMetadata, *, interactif: bool | None = None) -> ResultatHosts:
    """Retire le bloc de ce catalogue. Sans bloc, ne touche à rien."""
    return _appliquer(repo_meta, [], interactif)
