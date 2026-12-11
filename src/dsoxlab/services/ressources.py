"""Les ressources que dsoxlab fait tourner sur le poste, et la mémoire qu'elles prennent.

Issue #443. L'espace de formation, comme ``dsoxlab infra resources``, doit dire
d'un coup d'œil ce qui tourne : les machines virtuelles des catalogues (KVM et
Incus), celles de ``dsoxlab vm``, et les conteneurs des services de labs, avec
leur état et leur mémoire.

Ce module est EN LECTURE SEULE : il interroge virsh, incus et docker, il ne crée,
n'arrête et ne retire rien.

Trois règles
------------

- **Une sonde qui n'aboutit pas ne s'affiche pas en vide.** Chaque source a un
  état : ``measured`` (la liste fait foi, même vide), ``absent`` (l'outil n'est
  pas installé, ce poste n'utilise pas ce provider) et ``not_measured`` (l'outil
  est là mais n'a pas répondu). Une liste vide de ``not_measured`` ferait croire
  qu'il n'y a rien.
- **Aucun nom de catalogue ni de produit dans le code.** Une machine est à
  dsoxlab quand l'index de provenance la consigne, ou quand elle porte nos
  métadonnées (namespace libvirt, clés ``user.dsoxlab.*`` d'Incus). Un conteneur
  l'est quand son nom commence par ``dsoxlab-`` ; son catalogue est l'identifiant
  de dépôt connu le plus long qui préfixe son nom.
- **La mémoire occupée n'est donnée que si l'outil la mesure** : RSS du processus
  QEMU pour KVM (``dommemstat``), usage de l'instance pour Incus, ``docker stats``
  pour un conteneur. Une machine arrêtée n'occupe rien ; une valeur illisible
  vaut ``None``, jamais 0.

Limite assumée de cette première version : les conteneurs qu'un service engendre
lui-même (``spawns``) ne portent pas le préfixe et n'apparaissent pas.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..i18n import _
from ..utils.shell import CommandResult, run_command
from . import provenance

SCHEMA = 1
#: Le daemon libvirt système, celui que visent les gabarits Terraform packagés.
URI_LIBVIRT = "qemu:///system"
#: Délai d'une sonde : la fenêtre doit répondre vite, même si un daemon traîne.
DELAI = 15

MESURE = "measured"
ABSENT = "absent"
NON_MESURE = "not_measured"

EN_COURS = "running"
EN_PAUSE = "paused"
ARRETE = "stopped"


@dataclass(frozen=True)
class Ressource:
    """Une machine ou un conteneur, et ce qu'il prend en mémoire."""

    nom: str
    type: str
    catalogue: str | None
    etat: str
    memoire_allouee: int | None = None
    memoire_occupee: int | None = None

    def en_json(self) -> dict[str, Any]:
        return {
            "name": self.nom, "type": self.type, "catalog": self.catalogue,
            "state": self.etat, "memory_allocated": self.memoire_allouee,
            "memory_used": self.memoire_occupee,
        }


@dataclass
class Source:
    """Un provider interrogé : son état de mesure et ses ressources."""

    type: str
    etat: str
    detail: str = ""
    ressources: list[Ressource] = field(default_factory=list)

    def en_json(self) -> dict[str, Any]:
        return {
            "type": self.type, "status": self.etat, "detail": self.detail,
            "resources": [r.en_json() for r in self.ressources],
        }


@dataclass
class Inventaire:
    sources: list[Source]
    hote_total: int | None
    hote_disponible: int | None

    def ressources(self) -> list[Ressource]:
        return [r for s in self.sources for r in s.ressources]

    def occupee_par_dsoxlab(self) -> int:
        return sum(r.memoire_occupee or 0 for r in self.ressources())

    def par_catalogue(self) -> dict[str, int]:
        totaux: dict[str, int] = {}
        for r in self.ressources():
            cle = r.catalogue or ""
            totaux[cle] = totaux.get(cle, 0) + (r.memoire_occupee or 0)
        return dict(sorted(totaux.items(), key=lambda kv: (-kv[1], kv[0])))

    def en_json(self) -> dict[str, Any]:
        return {
            "schema": SCHEMA,
            "host": {"memory_total": self.hote_total, "memory_available": self.hote_disponible},
            "sources": [s.en_json() for s in self.sources],
            "dsoxlab_memory_used": self.occupee_par_dsoxlab(),
            "by_catalog": [{"catalog": c or None, "memory_used": m}
                           for c, m in self.par_catalogue().items()],
        }


# ── utilitaires ───────────────────────────────────────────────────────────────

_UNITES = {"": 1, "b": 1, "k": 1000, "kb": 1000, "kib": 1024, "m": 1000**2, "mb": 1000**2,
           "mib": 1024**2, "g": 1000**3, "gb": 1000**3, "gib": 1024**3,
           "t": 1000**4, "tb": 1000**4, "tib": 1024**4}


def taille_en_octets(texte: str) -> int | None:
    """« 2GiB », « 168.7MiB », « 1536MB » en octets ; None si illisible."""
    m = re.fullmatch(r"\s*([0-9]+(?:\.[0-9]+)?)\s*([a-zA-Z]*)\s*", texte or "")
    if not m:
        return None
    facteur = _UNITES.get(m.group(2).lower())
    return None if facteur is None else int(float(m.group(1)) * facteur)


def _sonde(cmd: list[str]) -> tuple[str, CommandResult]:
    """Lance une sonde ; rend l'état de mesure qu'elle permet et son résultat."""
    resultat = run_command(cmd, check=False, timeout=DELAI)
    if resultat.failure == "not_found":
        return ABSENT, resultat
    if not resultat.ok:
        return NON_MESURE, resultat
    return MESURE, resultat


def _raison(resultat: CommandResult) -> str:
    if resultat.failure == "timeout":
        return _("ressources_raison_delai")
    ligne = (resultat.stderr or resultat.stdout).strip().splitlines()
    return ligne[0][:160] if ligne else _("ressources_raison_code", code=resultat.returncode)


def _consignees(provider: str) -> dict[str, str]:
    """Ressource -> catalogue, d'après l'index de provenance de tous les dépôts."""
    return {o.resource: o.catalog_id for o in provenance.toutes_les_origines()
            if o.provider == provider}


# ── KVM ───────────────────────────────────────────────────────────────────────

_ETATS_VIRSH = {"running": EN_COURS, "paused": EN_PAUSE, "shut off": ARRETE}


def _kvm() -> Source:
    etat, liste = _sonde(["virsh", "-c", URI_LIBVIRT, "list", "--all", "--name"])
    if etat != MESURE:
        return Source("kvm", etat, "" if etat == ABSENT else _raison(liste))
    consignes = _consignees("kvm")
    source = Source("kvm", MESURE)
    for nom in (n.strip() for n in liste.stdout.splitlines() if n.strip()):
        catalogue = consignes.get(nom)
        if catalogue is None:
            origine = provenance.lire_sur_la_ressource(nom, "kvm")
            if origine is None:
                continue
            catalogue = origine.catalog_id or None
        source.ressources.append(_domaine(nom, catalogue))
    return source


def _domaine(nom: str, catalogue: str | None) -> Ressource:
    info = run_command(["virsh", "-c", URI_LIBVIRT, "dominfo", nom], check=False, timeout=DELAI)
    champs = dict(
        (cle.strip(), valeur.strip())
        for cle, _sep, valeur in (ligne.partition(":") for ligne in info.stdout.splitlines())
    ) if info.ok else {}
    etat = _ETATS_VIRSH.get(champs.get("State", ""), champs.get("State") or "unknown")
    allouee = taille_en_octets(champs.get("Max memory", ""))
    occupee = None
    if etat in (EN_COURS, EN_PAUSE):
        stats = run_command(["virsh", "-c", URI_LIBVIRT, "dommemstat", nom], check=False, timeout=DELAI)
        rss = re.search(r"^rss\s+(\d+)", stats.stdout, re.MULTILINE) if stats.ok else None
        occupee = int(rss.group(1)) * 1024 if rss else None
    elif etat == ARRETE:
        occupee = 0
    return Ressource(nom, "kvm", catalogue, etat, allouee, occupee)


# ── Incus ─────────────────────────────────────────────────────────────────────

_ETATS_INCUS = {"Running": EN_COURS, "Frozen": EN_PAUSE, "Stopped": ARRETE}


def _incus() -> Source:
    etat, liste = _sonde(["incus", "list", "--format", "json"])
    if etat != MESURE:
        return Source("incus", etat, "" if etat == ABSENT else _raison(liste))
    try:
        instances = json.loads(liste.stdout or "[]")
    except json.JSONDecodeError:
        return Source("incus", NON_MESURE, _("ressources_raison_illisible"))
    consignes = _consignees("incus")
    source = Source("incus", MESURE)
    for instance in instances if isinstance(instances, list) else []:
        ressource = _instance(instance, consignes)
        if ressource is not None:
            source.ressources.append(ressource)
    return source


def _instance(instance: Any, consignes: dict[str, str]) -> Ressource | None:
    if not isinstance(instance, dict):
        return None
    nom = str(instance.get("name", ""))
    brut = instance.get("config")
    config: dict[str, Any] = brut if isinstance(brut, dict) else {}
    catalogue = consignes.get(nom) or config.get(provenance.PREFIXE_INCUS + "catalog_id")
    if catalogue is None and not any(str(k).startswith(provenance.PREFIXE_INCUS) for k in config):
        return None
    statut = str(instance.get("status", ""))
    etat = _ETATS_INCUS.get(statut, statut.lower() or "unknown")
    etat_brut = instance.get("state")
    memoire = etat_brut.get("memory") if isinstance(etat_brut, dict) else None
    usage = memoire.get("usage") if isinstance(memoire, dict) else None
    occupee = int(usage) if isinstance(usage, int) and etat != ARRETE else (0 if etat == ARRETE else None)
    return Ressource(nom, str(instance.get("type") or "incus"), catalogue or None, etat,
                     taille_en_octets(str(config.get("limits.memory", ""))), occupee)


# ── Docker ────────────────────────────────────────────────────────────────────

_ETATS_DOCKER = {"running": EN_COURS, "paused": EN_PAUSE, "exited": ARRETE,
                 "created": ARRETE, "dead": ARRETE}


def depots_connus() -> list[str]:
    """Les identifiants de dépôt que dsoxlab a déjà servis, lus sur le disque."""
    racine = provenance._racine_d_etat()
    return sorted(p.name for p in racine.iterdir() if p.is_dir()) if racine.is_dir() else []


def catalogue_d_un_conteneur(nom: str, depots: Iterable[str]) -> str | None:
    """Le dépôt dont ``dsoxlab-<id>-`` préfixe le nom, le plus long l'emportant."""
    candidats = [d for d in depots
                 if nom.startswith("dsoxlab-" + re.sub(r"[^A-Za-z0-9_.-]", "-", d) + "-")]
    return max(candidats, key=len) if candidats else None


def _docker() -> Source:
    etat, liste = _sonde(["docker", "ps", "-a", "--filter", "name=dsoxlab-",
                          "--format", "{{json .}}"])
    if etat != MESURE:
        return Source("docker", etat, "" if etat == ABSENT else _raison(liste))
    conteneurs = []
    for ligne in liste.stdout.splitlines():
        try:
            conteneurs.append(json.loads(ligne))
        except json.JSONDecodeError:
            continue
    noms = [str(c.get("Names", "")) for c in conteneurs if str(c.get("Names", "")).startswith("dsoxlab-")]
    occupation = _occupation_docker([n for n, c in zip(noms, conteneurs, strict=False)
                                     if c.get("State") in ("running", "paused")])
    depots = depots_connus()
    source = Source("docker", MESURE)
    for conteneur in conteneurs:
        nom = str(conteneur.get("Names", ""))
        if not nom.startswith("dsoxlab-"):
            continue
        etat_c = _ETATS_DOCKER.get(str(conteneur.get("State", "")), str(conteneur.get("State") or "unknown"))
        occupee = 0 if etat_c == ARRETE else occupation.get(nom)
        source.ressources.append(Ressource(nom, "docker", catalogue_d_un_conteneur(nom, depots),
                                           etat_c, None, occupee))
    return source


def _occupation_docker(noms: list[str]) -> dict[str, int]:
    if not noms:
        return {}
    stats = run_command(["docker", "stats", "--no-stream", "--format", "{{json .}}", *noms],
                        check=False, timeout=DELAI)
    occupation: dict[str, int] = {}
    for ligne in stats.stdout.splitlines() if stats.ok else []:
        try:
            donnees = json.loads(ligne)
        except json.JSONDecodeError:
            continue
        valeur = taille_en_octets(str(donnees.get("MemUsage", "")).split("/")[0])
        if valeur is not None:
            occupation[str(donnees.get("Name", ""))] = valeur
    return occupation


# ── le poste ──────────────────────────────────────────────────────────────────

def memoire_du_poste(meminfo: Path = Path("/proc/meminfo")) -> tuple[int | None, int | None]:
    """(totale, disponible) en octets, ou None pour une valeur illisible."""
    try:
        texte = meminfo.read_text(encoding="utf-8")
    except OSError:
        return None, None
    valeurs = {}
    for ligne in texte.splitlines():
        cle, _sep, reste = ligne.partition(":")
        m = re.match(r"\s*(\d+)\s*kB", reste)
        if m:
            valeurs[cle] = int(m.group(1)) * 1024
    return valeurs.get("MemTotal"), valeurs.get("MemAvailable")


def inventorier() -> Inventaire:
    """Interroge chaque source ; aucune ne fait échouer les autres."""
    total, disponible = memoire_du_poste()
    return Inventaire([_kvm(), _incus(), _docker()], total, disponible)


# ── le rendu, pour l'espace de formation et le terminal ──────────────────────

def _taille(octets: int | None) -> str:
    if octets is None:
        return _("ressources_non_mesure_court")
    if octets == 0:
        return "0"
    if octets >= 1024**3:
        return _("ressources_taille_gio", valeur=f"{octets / 1024**3:.1f}")
    if octets >= 1024**2:
        return _("ressources_taille_mio", valeur=f"{octets / 1024**2:.1f}")
    return _("ressources_taille_kio", valeur=str(octets // 1024))


def _libelle_etat(etat: str) -> str:
    return {
        EN_COURS: _("ressources_etat_en_cours"),
        EN_PAUSE: _("ressources_etat_en_pause"),
        ARRETE: _("ressources_etat_arrete"),
    }.get(etat, etat)


def _titre_source(type_: str) -> str:
    return {
        "kvm": _("ressources_source_kvm"),
        "incus": _("ressources_source_incus"),
        "docker": _("ressources_source_docker"),
    }.get(type_, type_)


def _cellule(texte: str) -> str:
    return texte.replace("|", "\\|")


def _bloc_source(source: Source) -> list[str]:
    """Le titre d'une source, puis son tableau ou la phrase qui dit pourquoi il manque."""
    lignes = [f"## {_titre_source(source.type)}", ""]
    if source.etat == ABSENT:
        return [*lignes, _("ressources_source_absente"), ""]
    if source.etat == NON_MESURE:
        return [*lignes, _("ressources_source_non_mesuree", detail=source.detail), ""]
    if not source.ressources:
        return [*lignes, _("ressources_source_vide"), ""]
    entete = (_("ressources_col_nom"), _("ressources_col_catalogue"), _("ressources_col_etat"),
              _("ressources_col_allouee"), _("ressources_col_occupee"))
    lignes += ["| " + " | ".join(entete) + " |", "|---|---|---|---|---|"]
    for r in source.ressources:
        cellules = (f"`{r.nom}`", r.catalogue or _("ressources_catalogue_inconnu"),
                    _libelle_etat(r.etat),
                    _taille(r.memoire_allouee) if r.memoire_allouee is not None else "-",
                    _taille(r.memoire_occupee))
        lignes.append("| " + " | ".join(_cellule(c) for c in cellules) + " |")
    return [*lignes, ""]


def _bloc_poste(inventaire: Inventaire) -> list[str]:
    """La mémoire du poste, la part de dsoxlab, et le total par catalogue."""
    lignes = [f"## {_('ressources_titre_poste')}", "",
              _("ressources_poste", total=_taille(inventaire.hote_total),
                disponible=_taille(inventaire.hote_disponible),
                dsoxlab=_taille(inventaire.occupee_par_dsoxlab()))]
    par_catalogue = {c: m for c, m in inventaire.par_catalogue().items() if m}
    if par_catalogue:
        lignes += ["", "| " + _("ressources_col_catalogue") + " | " + _("ressources_col_occupee") + " |",
                   "|---|---|"]
        lignes += [f"| {_cellule(c or _('ressources_catalogue_inconnu'))} | {_taille(m)} |"
                   for c, m in par_catalogue.items()]
    return lignes


def en_markdown(inventaire: Inventaire) -> str:
    """Le document que la fenêtre Ressources affiche, déjà traduit."""
    lignes: list[str] = [_("ressources_intro"), ""]
    for source in inventaire.sources:
        lignes += _bloc_source(source)
    lignes += _bloc_poste(inventaire)
    lignes += ["", _("ressources_lecture_seule")]
    return "\n".join(lignes) + "\n"
