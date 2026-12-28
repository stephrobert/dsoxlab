"""Les collections Ansible qu'un catalogue exige, et celles qui sont là.

Défaut rapporté par deux utilisateurs (kubernetes-dsoxlab-training#94) : sur
une machine fraîche, **tous** les labs de ce catalogue échouaient au `run`, sur
un `couldn't resolve module/action 'community.general.modprobe'`. La cause
tient en une phrase : `ansible-core` ne fournit que `ansible.builtin`, les
collections ne sont pas des paquets Python, et rien ne les installe.

Le mainteneur ne reproduisait pas, et pour une raison instructive : sa machine
portait douze collections installées au fil d'années de travail. C'est le cas
d'école du défaut qu'on ne voit jamais chez soi.

Ce module mesure donc les deux moitiés du problème :

- ce que le catalogue **exige**, et c'est lui qui le dit. D'abord son
  `requirements.yml` racine, la convention Ansible, versionnée et porteuse des
  bornes de version ; à défaut, les modules appelés en FQCN dans les playbooks
  que dsoxlab joue lui-même (`setup.yaml`, `cleanup.yaml`, `shared/`) ;
- ce qui est **installé**, demandé à `ansible-galaxy`.

Le geste de réparation ne passe jamais par Galaxy (décision du 2026-12-28 :
galaxy.ansible.com a été compromis, et une collection s'exécute sur le
contrôleur avec les droits du compte). Seul se joue un `requirements.yml` dont
chaque entrée est une source Git épinglée par le catalogue, avec `--no-deps` :
le catalogue déclare lui-même les dépendances. Sans un tel fichier, le
diagnostic nomme le manque et ne propose rien.

Ce que la `solution/` d'un lab appelle ne compte pas : c'est le travail de
l'apprenant, et souvent le sujet même du lab.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from ..infra.ansible import commande_ansible_galaxy
from ..utils.shell import run_command

#: Un module appelé en FQCN, en tête de tâche. `ansible.builtin` est exclu à la
#: lecture : il vient avec ansible-core, et ne s'installe pas.
_MODULE = re.compile(r"^\s+([a-z0-9_]+)\.([a-z0-9_]+)\.[a-z0-9_]+:\s*$", re.MULTILINE)

#: La convention Ansible, à la racine du catalogue.
_REQUIREMENTS = "requirements.yml"

#: L'ancien fichier de repli (issue #538), lu tant qu'un catalogue n'a pas
#: converti son `requirements.yml` : chaque collection ET ses dépendances
#: déclarées par leur dépôt Git.
_REQUIREMENTS_GIT = "requirements.git.yml"

#: Le nom `espace.collection` au bout d'une URL Git, `.git` et `,version` ôtés.
_NOM_DANS_URL = re.compile(r"/([a-z0-9_]+\.[a-z0-9_]+?)(?:\.git)?/?(?:,.*)?$")

#: Au-delà, on cesse de lire : un catalogue aux centaines de playbooks ne doit
#: pas rallonger `doctor` de plusieurs secondes. La limite est haute devant les
#: 176 playbooks du plus gros catalogue mesuré.
_PLAFOND_DE_FICHIERS = 600


@dataclass(frozen=True)
class BesoinsEnCollections:
    """Ce que le catalogue exige, et ce qui manque pour le jouer."""

    #: Collection -> le fichier qui l'exige, pour pouvoir le nommer.
    exigees: dict[str, str] = field(default_factory=dict)
    installees: frozenset[str] = frozenset()
    #: ``False`` quand `ansible-galaxy` n'a pas répondu : on ne conclut alors
    #: NI que tout va bien, NI que tout manque.
    mesurable: bool = True
    #: Le fichier de dépendances du catalogue écrit en sources Git, le seul
    #: qu'on accepte de jouer. ``None`` quand le catalogue n'en a pas, ou que
    #: son fichier nomme au moins une collection par son nom Galaxy.
    declaration: Path | None = None

    @property
    def manquantes(self) -> list[str]:
        if not self.mesurable:
            return []
        return sorted(set(self.exigees) - self.installees)


def playbooks_joues(racine: Path) -> list[Path]:
    """Les playbooks que dsoxlab lance, et eux seuls.

    `shared/` est inclus parce que les `setup.yaml` y délèguent le gros du
    travail : sur `kubernetes`, un unique `shared/noeud-kubernetes.yml` est
    joué par les 64 labs, et c'est lui qui portait le module manquant.
    """
    fichiers: list[Path] = []
    for motif in ("labs/**/setup.yaml", "labs/**/cleanup.yaml"):
        fichiers += sorted(racine.glob(motif))
    partage = racine / "shared"
    if partage.is_dir():
        fichiers += sorted(partage.rglob("*.yml")) + sorted(partage.rglob("*.yaml"))
    return [f for f in fichiers[:_PLAFOND_DE_FICHIERS] if f.is_file()]


def _entrees(fichier: Path) -> list[object] | None:
    """Les entrées `collections:` d'un fichier de dépendances, ou ``None``."""
    if not fichier.is_file():
        return None
    try:
        document = yaml.safe_load(fichier.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        return None
    if not isinstance(document, dict):
        return None
    entrees = document.get("collections") or []
    return entrees if isinstance(entrees, list) else None


def _source(entree: object) -> str | None:
    nom = entree.get("name") if isinstance(entree, dict) else entree
    return nom if isinstance(nom, str) else None


def _est_git(entree: object) -> bool:
    """Une entrée qui ne passe pas par Galaxy : un dépôt Git nommé par son URL."""
    source = _source(entree)
    if source is None:
        return False
    if isinstance(entree, dict) and entree.get("type") == "git":
        return True
    return source.startswith("git+") or source.endswith(".git")


def _nom_de_collection(entree: object) -> str | None:
    source = _source(entree)
    if source is None:
        return None
    if _est_git(entree):
        trouve = _NOM_DANS_URL.search(source)
        return trouve.group(1) if trouve else None
    return source if source.count(".") == 1 else None


def collections_declarees(racine: Path) -> dict[str, str]:
    """Ce que le `requirements.yml` racine déclare, s'il existe.

    Le format admet une chaîne (`- community.general`) comme un mapping
    (`- name: ...`). Une source Git se nomme par son URL : le nom de la
    collection s'y lit quand le dépôt le porte (`.../ansible.posix.git`), et
    sinon l'entrée ne compte pas ici. Les modules appelés la retrouvent.
    """
    declarees: dict[str, str] = {}
    for entree in _entrees(racine / _REQUIREMENTS) or []:
        nom = _nom_de_collection(entree)
        if nom:
            declarees.setdefault(nom, _REQUIREMENTS)
    return declarees


def fichier_git(racine: Path) -> Path | None:
    """Le fichier de dépendances qu'on accepte de jouer, s'il y en a un.

    Toutes ses entrées doivent être des sources Git : une seule entrée
    nommée à la Galaxy, et le fichier entier partirait sur Galaxy. Le
    `requirements.yml` d'abord, puis l'ancien `requirements.git.yml`.
    """
    for nom in (_REQUIREMENTS, _REQUIREMENTS_GIT):
        entrees = _entrees(racine / nom)
        if entrees and all(_est_git(entree) for entree in entrees):
            return racine / nom
    return None


def collections_appelees(racine: Path) -> dict[str, str]:
    """Les collections appelées par les playbooks joués, et où les trouver.

    Lire les appels, et pas seulement la déclaration, attrape le cas que le
    `requirements.yml` ne dit pas : un module ajouté dans un `setup.yaml` sans
    que personne ait pensé à compléter la liste.
    """
    appelees: dict[str, str] = {}
    for fichier in playbooks_joues(racine):
        try:
            texte = fichier.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for espace, collection in _MODULE.findall(texte):
            if espace == "ansible" and collection == "builtin":
                continue
            nom = f"{espace}.{collection}"
            appelees.setdefault(nom, str(fichier.relative_to(racine)))
    return appelees


def collections_installees() -> frozenset[str] | None:
    """Ce qu'`ansible-galaxy` déclare, ou ``None`` s'il n'a pas répondu.

    La sortie JSON est un mapping chemin -> {collection: {version}}. Une
    installation peut en avoir plusieurs, et c'est l'union qui compte.
    """
    resultat = run_command(
        [commande_ansible_galaxy(), "collection", "list", "--format", "json"],
        check=False,
        timeout=30,
    )
    if not resultat.ok:
        return None
    try:
        document = json.loads(resultat.stdout)
    except (ValueError, TypeError):
        return None
    if not isinstance(document, dict):
        return None
    noms: set[str] = set()
    for contenu in document.values():
        if isinstance(contenu, dict):
            noms.update(str(nom) for nom in contenu)
    return frozenset(noms)


def geste_d_installation(besoins: BesoinsEnCollections) -> list[str] | None:
    """La commande qui installe ce qui manque, ou ``None`` s'il n'y en a pas de sûre.

    Jamais depuis Galaxy (décision du 2026-12-28, Galaxy compromis) : on ne
    joue que le fichier du catalogue écrit en sources Git, épinglées par le
    catalogue, et avec `--no-deps`. Sans lui, ansible-galaxy irait chercher
    sur Galaxy les dépendances d'une collection Git. Le catalogue les déclare
    donc lui-même, dans le même fichier.

    Un seul endroit la construit, parce que deux appelants la proposent
    (`doctor --fix` et `catalog add`) et qu'ils doivent dire la même chose.
    """
    if besoins.declaration is None:
        return None
    return [
        commande_ansible_galaxy(), "collection", "install",
        "-r", str(besoins.declaration), "--no-deps",
    ]


def mesurer(racine: Path) -> BesoinsEnCollections:
    """Confronte ce que le catalogue exige à ce qui est installé."""
    declarees = collections_declarees(racine)
    exigees = {**collections_appelees(racine), **declarees}
    declaration = fichier_git(racine)
    if not exigees:
        # Rien à vérifier : on n'interroge pas ansible-galaxy pour rien, et le
        # contrôle restera vert sans avoir eu besoin de lui.
        return BesoinsEnCollections(exigees={}, installees=frozenset())
    installees = collections_installees()
    if installees is None:
        return BesoinsEnCollections(
            exigees=exigees, mesurable=False, declaration=declaration
        )
    return BesoinsEnCollections(
        exigees=exigees, installees=installees, declaration=declaration,
    )
