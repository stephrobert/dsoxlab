"""Validation protégée : mesures collectées en local, note calculée par le serveur.

Voir docs/decisions/0015-protected-validation.md (issue #424).

CE QUE CE MODULE NE FAIT JAMAIS

- Il ne parle qu'à l'API du portail ``learning.sync``, celle à laquelle la
  session est liée. Le bloc ``learning.protected`` ne porte aucune adresse.
- Il ne collecte que ce que ``collect:`` déclare : le type et le mode des
  entrées du répertoire de travail (``files``), et le contenu des seuls fichiers
  nommés un par un (``content``). Jamais rien hors de ce répertoire, jamais à
  travers un lien symbolique.
- Il ne calcule aucun score : le score de ce mode est celui du serveur.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import stat
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ..models.lab import CollectorSpec, LabDefinition
from ..models.repo import RepoMetadata
from ..sync import ErreurPortail, SyncIndisponible, transport
from . import sync_service
from .lab_state import repertoire_etat
from .revision_catalogue import revision_du_catalogue
from .tentative import empreinte_du_lab

logger = logging.getLogger(__name__)

PROTOCOLE = "dsoxlab-challenge/1"
DELAI = 20.0
#: Le dernier document envoyé sans note reçue.
FICHIER_ENVOI = "envoi-protege.json"

#: Bornes du collecteur `files` : un répertoire de travail d'épreuve est petit.
#: Au-delà, la collecte s'arrête et le dit (`truncated`), au lieu d'envoyer un
#: inventaire du disque.
ENTREES_MAX = 500
PROFONDEUR_MAX = 4
#: Taille maximale d'un fichier envoyé par le collecteur `content`.
CONTENU_MAX = 64 * 1024


def est_protege(repo_meta: RepoMetadata | None) -> bool:
    """Vrai si le catalogue déclare ``learning.protected``, quelle qu'en soit la forme."""
    return repo_meta is not None and repo_meta.learning.protected is not None


def portail(repo_meta: RepoMetadata | None) -> sync_service.Portail:
    """Le portail qui note ce catalogue, ou une erreur qui nomme le manque."""
    if repo_meta is None or repo_meta.learning.protected is None:
        raise SyncIndisponible("protege_non_declare")
    protocole = repo_meta.learning.protected.protocol
    if protocole != PROTOCOLE:
        raise SyncIndisponible("protege_protocole_inconnu", declare=protocole or "-", attendu=PROTOCOLE)
    return sync_service.configuration(repo_meta)


def _refus(erreur: urllib.error.HTTPError, chemin: str) -> dict[str, Any]:
    """La réponse d'une collecte incomplète (422), sinon ``ErreurPortail``."""
    try:
        charge = json.loads(transport.lire_erreur(erreur).decode("utf-8", "replace"))
    except ValueError:
        charge = {}
    if not isinstance(charge, dict):
        charge = {}
    if erreur.code == 422 and charge.get("verdict") == "not_evaluated":
        # Pas un refus : une collecte incomplète, que le serveur n'a pas notée.
        return charge
    bloc = charge.get("erreur")
    if not isinstance(bloc, dict):
        bloc = {}
    attente = bloc.get("retry_after")
    code = str(bloc.get("code") or "http")
    logger.warning("Protected validation refused %s: %s %s", chemin, erreur.code, code)
    raise ErreurPortail(
        int(erreur.code), code,
        detail=str(attente) if isinstance(attente, int) and not isinstance(attente, bool) else "",
    ) from None


def envoyer(p: sync_service.Portail, lab_id: str, doc: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    """Envoie le document. Rend (statut, réponse) : 200 noté, 422 non évalué."""
    session = sync_service.session_valide(p.identite)
    chemin = f"/v1/challenges/{urllib.parse.quote(lab_id, safe='')}/envois"
    requete = urllib.request.Request(  # noqa: S310 — adresse validée par sync_service.configuration
        f"{p.api.rstrip('/')}{chemin}",
        data=json.dumps(doc, ensure_ascii=False).encode("utf-8"),
        headers={
            "authorization": f"Bearer {session.acces}",
            "content-type": "application/json",
            "accept": "application/json",
            "user-agent": "dsoxlab",
        },
        method="POST",
    )
    logger.info("Protected validation call POST %s", chemin)
    try:
        statut, brut = transport.ouvrir(requete, DELAI)
    except urllib.error.HTTPError as erreur:
        return 422, _refus(erreur, chemin)
    except urllib.error.URLError as erreur:
        logger.warning("Protected validation server unreachable: %s", erreur.reason)
        raise ErreurPortail(0, "injoignable", detail=str(erreur.reason)) from None
    try:
        charge = json.loads(brut.decode("utf-8"))
    except ValueError:
        raise ErreurPortail(0, "reponse_illisible") from None
    if not isinstance(charge, dict) or not isinstance(charge.get("score"), int):
        raise ErreurPortail(0, "reponse_illisible")
    return statut, charge


# ─── collecte ────────────────────────────────────────────────────────

def _genre(mode: int) -> str:
    if stat.S_ISDIR(mode):
        return "dir"
    if stat.S_ISREG(mode):
        return "file"
    if stat.S_ISLNK(mode):
        return "symlink"
    return "other"


def _collecter_fichiers(racine: Path) -> dict[str, Any]:
    """Type et mode de chaque entrée sous ``racine``, sans suivre les liens."""
    if not racine.is_dir():
        return {"kind": "files", "error": "root_missing"}
    entrees: dict[str, dict[str, str]] = {}
    tronque = False
    for dossier, sous, fichiers in os.walk(racine, followlinks=False):
        profondeur = len(Path(dossier).relative_to(racine).parts)
        if profondeur >= PROFONDEUR_MAX:
            sous[:] = []
        for nom in sorted(sous) + sorted(fichiers):
            if len(entrees) >= ENTREES_MAX:
                tronque = True
                break
            chemin = Path(dossier) / nom
            mode = chemin.lstat().st_mode
            entrees[chemin.relative_to(racine).as_posix()] = {
                "type": _genre(mode),
                "mode": f"{stat.S_IMODE(mode):04o}",
            }
    return {"kind": "files", "root": "workdir", "files": entrees, "truncated": tronque}


def _lire_borne(fichier: Path) -> bytes | None:
    """Au plus ``CONTENU_MAX + 1`` octets d'un fichier ordinaire, sinon ``None``."""
    # O_NONBLOCK : un tube nommé posé à la place du fichier ne bloque pas.
    descripteur = os.open(fichier, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descripteur, "rb") as flux:
        if not stat.S_ISREG(os.fstat(descripteur).st_mode):
            return None
        return flux.read(CONTENU_MAX + 1)


def _collecter_contenu(racine: Path, chemin: str) -> dict[str, Any]:
    """Le texte d'un fichier nommé, ou la raison pour laquelle il ne part pas."""
    base = {"kind": "content", "path": chemin}
    fichier = racine / chemin
    try:
        # `racine` est déjà résolue : un écart signale un lien symbolique, au
        # bout du chemin ou au milieu, qui sortirait du répertoire de travail.
        if fichier.resolve(strict=True) != fichier:
            return {**base, "error": "symlink"}
        brut = _lire_borne(fichier)
    except FileNotFoundError:
        return {**base, "error": "missing"}
    except OSError:
        return {**base, "error": "unreadable"}
    if brut is None:
        return {**base, "error": "not_a_file"}
    if len(brut) > CONTENU_MAX:
        return {**base, "error": "too_large"}
    try:
        texte = brut.decode("utf-8")
    except UnicodeDecodeError:
        return {**base, "error": "not_text"}
    return {**base, "content": texte, "sha256": hashlib.sha256(brut).hexdigest()}


def _collecter(spec: CollectorSpec, lab: LabDefinition) -> dict[str, Any]:
    if spec.kind == "files" and spec.root == "workdir":
        return _collecter_fichiers((lab.path / lab.runtime.workdir).resolve())
    if spec.kind == "content" and spec.root == "workdir":
        return _collecter_contenu((lab.path / lab.runtime.workdir).resolve(), spec.path)
    # Un collecteur que ce moteur ne connaît pas n'invente rien : il le dit, et
    # le serveur rendra ses critères `not_evaluated`.
    return {"kind": spec.kind, "error": "unsupported_collector"}


def collecter(lab: LabDefinition) -> dict[str, Any]:
    return {spec.id: _collecter(spec, lab) for spec in lab.collect}


def document(
    root: Path, repo_meta: RepoMetadata, lab: LabDefinition,
    observations: dict[str, Any], version_moteur: str,
) -> dict[str, Any]:
    """Le document envoyé, tel quel : c'est aussi ce que l'apprenant relit avant d'accepter."""
    return {
        "schema": "dsoxlab-observations",
        "version": 1,
        "catalog": repo_meta.id,
        "lab": lab.id,
        "lab_digest": empreinte_du_lab(lab),
        "catalog_revision": revision_du_catalogue(root) or "unknown",  # le serveur exige un texte
        "operationId": str(uuid.uuid4()),
        "collected_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "engine_version": version_moteur,
        "observations": observations,
    }


# ─── renvoi après une coupure ────────────────────────────────────────

def a_envoyer(root: Path, lab: LabDefinition, doc: dict[str, Any]) -> dict[str, Any]:
    """Le document à envoyer, retenu AVANT l'envoi.

    Si un envoi des mêmes mesures est resté sans note, c'est lui qui repart, à
    l'identique : le serveur a peut-être répondu dans le vide, et le même
    ``operationId`` lui fait rendre le même résultat sans compter deux envois.
    """
    etat = repertoire_etat(root, lab.id)
    try:
        ancien = json.loads((etat / FICHIER_ENVOI).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        ancien = None
    if isinstance(ancien, dict) and all(
        ancien.get(cle) == doc[cle] for cle in ("catalog", "lab", "lab_digest", "observations")
    ):
        return ancien
    etat.mkdir(parents=True, exist_ok=True)
    (etat / FICHIER_ENVOI).write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    return doc


def oublier_envoi(root: Path, lab: LabDefinition) -> None:
    """Après une note reçue : le prochain envoi sera un nouvel envoi."""
    (repertoire_etat(root, lab.id) / FICHIER_ENVOI).unlink(missing_ok=True)
