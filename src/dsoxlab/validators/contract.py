"""Contrôles du contrat lus **à la source** : version, et clés inconnues.

Les autres validators itèrent sur ``discover_labs()``, donc sur ce qui a déjà
été chargé avec succès : un ``lab.yaml`` qui lève au parsing traverse toute la
validation sans un mot. C'est exactement le sort d'un fichier dont le
``schema_version`` est illisible ou trop récent : il n'existe plus pour le reste
de la chaîne, et le seul symptôme est un lab absent de ``list-labs``.

Ce contrôle-ci relit donc les fichiers du catalogue directement, avant toute
découverte, et ne regarde qu'une chose : le numéro de version du contrat. Il
voit ce que les autres ne peuvent pas voir.

Le second contrôle, :func:`validate_unknown_keys`, relève **les clés que le
moteur n'ira jamais lire**. Le parseur les ignore en silence — c'est une
garantie de la v1, et elle doit le rester : un outil v1 doit survivre à un
catalogue v1.1. Mais « toléré par le moteur » n'est pas « voulu par l'auteur ».
Quatre clés écrites de bonne foi dans les catalogues réels ne servaient à
personne, dont un ``exam_passing_score`` dans onze labs d'examen : leur auteur
croyait poser un seuil de réussite, et rien ne le posait. Une clé inconnue à
ce niveau est une faute de frappe ou une attente déçue, presque jamais une
extension délibérée — d'où un contrôle de lint, là où le parseur reste
tolérant.

Il ne compose aucune phrase : chaque anomalie porte une **clé i18n** et ses
paramètres, que la CLI rend dans la langue de l'apprenant. Un validator qui
écrirait ses messages en dur les afficherait dans une seule langue.
"""

from __future__ import annotations

import difflib
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from ..discovery.scanner import compter_fichiers_labs
from ..i18n import _
from ..models._contract import ContractError
from ..models.schema_version import (
    UnsupportedSchemaVersion,
    read_schema_version,
)
from ..security.urls import URLRefusee, url_de_portail


@dataclass(frozen=True)
class ContractIssue:
    """Une anomalie de version de contrat, prête à être traduite."""

    path: Path
    key: str
    """Clé i18n du message, présente dans ``strings/en.py`` ET ``strings/fr.py``."""

    params: dict[str, Any] = field(default_factory=dict)
    """Paramètres de substitution du message."""


@dataclass
class ContractReport:
    issues: list[ContractIssue] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.issues

    @property
    def meta_is_unreadable(self) -> bool:
        """Le ``meta.yml`` lui-même est-il en cause ?

        Il décrit tout le catalogue : ne pas savoir le lire rend chaque
        contrôle suivant douteux, alors qu'un lab isolé n'empêche pas de
        valider les autres. La CLI s'arrête dans un cas, poursuit dans l'autre.
        """
        return any(issue.path.name == "meta.yml" for issue in self.issues)


def _documents(root: Path) -> list[Path]:
    """Les fichiers du contrat, ``meta.yml`` puis les ``lab.yaml``.

    Même parcours que ``discovery/scanner.py``, y compris les ``tp-*`` de
    rétro-compat : un contrôle qui regarderait moins de fichiers que le moteur
    laisserait passer précisément ceux qu'il faut signaler.
    """
    documents: list[Path] = []
    meta = root / "meta.yml"
    if meta.is_file():
        documents.append(meta)
    if (root / "labs").exists():
        documents += sorted(
            chemin
            for chemin in (root / "labs").glob("**/*.yaml")
            if chemin.name == "lab.yaml"
        )
    documents += sorted(root.glob("tp-*/lab.yaml"))
    return documents


def validate_labs_chargeables(root: Path) -> ContractReport:
    """Les ``lab.yaml`` présents sur le disque que le moteur ne sait pas charger.

    Le trou que ce contrôle ferme (issue #198) : ``validate-structure`` itérait
    sur ``discover_labs()``, donc sur les survivants. Un ``lab.yaml`` dont le
    YAML est cassé, ou auquel manque un champ requis du parsing, traversait la
    validation sans un mot — et l'auteur lisait « ✔ tous les labs sont valides »
    sur un catalogue amputé de ce lab.

    C'est le motif que le lot 0.1.84 a corrigé partout ailleurs : **un contrôle
    qui n'a pas pu regarder ne conclut pas au vert.**

    Le ``schema_version`` trop récent n'est pas repris ici :
    :func:`validate_schema_versions` le dit déjà, et mieux, puisqu'il sait que la
    réparation est dans la version de l'outil et non dans le catalogue. Redire
    le même défaut sous deux formes ferait chercher deux causes.
    """
    from ..discovery.scanner import scan_catalog

    report = ContractReport()
    try:
        scan = scan_catalog(root)
    except UnsupportedSchemaVersion:
        # Le meta.yml vient du futur : validate_schema_versions l'a déjà dit, et
        # la CLI s'arrête là-dessus. Ne rien ajouter plutôt que lever ici.
        return report

    for chemin, raison in scan.illisibles:
        tete, position = _cause_lisible(raison)
        if position is None:
            report.issues.append(ContractIssue(
                path=chemin, key="lab_yaml_illisible", params={"raison": tete},
            ))
            continue
        ligne, colonne = position
        report.issues.append(ContractIssue(
            path=chemin, key="lab_yaml_illisible_position",
            params={"raison": tete, "ligne": ligne, "colonne": colonne},
        ))
    return report


#: ``line 12, column 8`` dans un message de PyYAML : la seule partie de sa prose
#: qui dise à l'auteur où regarder.
_POSITION_YAML = re.compile(r"line (\d+), column (\d+)")

#: Au-delà, on ne lit plus une cause, on lit un mur. Le journal garde le message
#: entier, et ``dsoxlab support`` le collecte.
_RAISON_MAX = 120


def _cause_lisible(raison: str) -> tuple[str, tuple[int, int] | None]:
    """La cause en une ligne, et la position que le message porte s'il en a une.

    Un ``ParserError`` de PyYAML fait six lignes, dont deux chemins absolus
    répétés. Affiché tel quel dans un rapport, il noie les autres anomalies — or
    le chemin du fichier est déjà sur la ligne, et le message entier est au
    journal, que ``dsoxlab support`` collecte. Ce qui manque à l'auteur, c'est
    **où** dans son fichier.

    Rendre les deux séparément, plutôt qu'une phrase : ce module ne compose
    aucun texte, c'est la CLI qui traduit. Une position collée ici en français
    s'afficherait telle quelle sous ``DSOXLAB_LANG=en``.
    """
    lignes = [ligne.strip() for ligne in raison.splitlines() if ligne.strip()]
    tete = lignes[0] if lignes else raison.strip()
    if len(tete) > _RAISON_MAX:
        tete = tete[:_RAISON_MAX].rstrip() + "…"
    position = _POSITION_YAML.search(raison)
    if position is None:
        return tete, None
    return tete, (int(position.group(1)), int(position.group(2)))


def validate_labs_declares(root: Path) -> ContractReport:
    """Les labs que le ``meta.yml`` déclare et dont aucun ``lab.yaml`` n'existe.

    L'autre moitié du même angle mort (issue #198). La découverte se fait **par
    chemin** : un lab existe si et seulement si ``labs/<chemin>/lab.yaml``
    existe, et le ``meta.yml`` ne fait qu'ordonner. Une entrée de
    ``sections[].labs[]`` qui ne correspond à rien était donc silencieuse des
    deux côtés — le lab n'apparaissait pas, et rien ne disait qu'on l'attendait.

    Le chemin est résolu exactement comme le scanner le fait, contre
    ``<root>/labs`` : deux définitions de « où est ce lab » finiraient par
    diverger, et c'est précisément ce qui produit un angle mort.
    """
    from ..discovery.repo import read_repo_metadata

    report = ContractReport()
    meta = root / "meta.yml"
    if not meta.is_file():
        return report
    try:
        repo_meta = read_repo_metadata(root)
    except (KeyError, ValueError, yaml.YAMLError):
        # Le meta.yml est en cause, et les contrôles de version le disent déjà.
        return report
    if repo_meta is None:
        # Le fichier existe mais ne porte aucune métadonnée exploitable : rien
        # n'est déclaré, donc rien ne manque.
        return report

    for section in repo_meta.sections:
        for declare in section.labs:
            if (root / "labs" / declare / "lab.yaml").is_file():
                continue
            report.issues.append(ContractIssue(
                # Le meta.yml porte la déclaration : c'est lui qu'on ouvre pour
                # corriger, pas un fichier qui n'existe pas.
                path=meta,
                key="lab_declare_absent",
                params={"chemin": declare, "section": section.id},
            ))
    return report


def validate_schema_versions(root: Path) -> ContractReport:
    """Signale tout ``schema_version`` non entier ou inconnu du catalogue.

    Un document illisible pour une autre raison (YAML cassé, racine qui n'est
    pas un mapping) n'est **pas** rapporté ici : ce n'est pas le sujet de ce
    contrôle, et les validators de structure le signalent déjà à leur manière.
    """
    report = ContractReport()

    for chemin in _documents(root):
        try:
            data = yaml.safe_load(chemin.read_text(encoding="utf-8"))
        except (OSError, yaml.YAMLError):
            continue  # hors sujet : ce contrôle ne parle que de version
        if not isinstance(data, dict):
            continue

        try:
            read_schema_version(data, chemin)
        except UnsupportedSchemaVersion as exc:
            report.issues.append(ContractIssue(
                path=chemin,
                key="schema_version_too_new",
                params={"found": exc.found, "supported": exc.supported},
            ))
        except ContractError as exc:
            # Le modèle porte désormais la clé et les faits : les recopier ici
            # ferait deux textes pour un seul défaut, qui finiraient par
            # diverger. Voir `models/_contract.py: ContractError`.
            report.issues.append(ContractIssue(
                path=chemin, key=exc.key, params=exc.params,
            ))

    return report


# ── Clés inconnues ────────────────────────────────────────────────────────────
#
# Les ensembles ci-dessous décrivent le contrat en **chemins pointés** :
# ``runtime.targets[].host`` désigne la clé ``host`` d'un élément de la liste
# ``targets`` du bloc ``runtime``. Ils sont l'exact reflet des ``properties``
# des schémas JSON publiés, et ``tests/test_json_schemas.py`` en fait foi : il
# dérive le même ensemble depuis ``schemas/*.json`` et exige l'égalité. Les
# schémas restent la référence publiée ; ces constantes sont ce que l'outil
# embarque, puisque ``schemas/`` ne fait pas partie de la roue.
#
# Un nœud SANS enfant déclaré ici est **opaque** : le contrôle n'y descend pas.
# C'est ce qui laisse passer les mappings libres du contrat —
# ``runtime.targets[].roles`` (rôle → FQDN), ``runtime.services[].env``
# (variables d'environnement) et ``infra.providers.<provider>`` (variables du
# module Terraform) — dont les clés appartiennent au catalogue, pas au moteur.

KNOWN_LAB_KEYS: frozenset[str] = frozenset({
    "schema_version",
    "id", "title", "level", "skills", "distros", "doc_url",
    "section", "description", "track", "difficulty", "estimated_time",
    "certification_tags", "prerequisites", "lab_type", "exam_passing_score", "exam_blocking_checks",
    "criteria", "feedback", "transfer_of", "status",
    "criteria[].id", "criteria[].tests", "criteria[].label", "criteria[].lessons",
    "bloc", "bloc_order",
    "runtime", "validation",
    "runtime.type", "runtime.targets", "runtime.default",
    "runtime.snapshot_required", "runtime.session", "runtime.workdir",
    "runtime.fixtures", "runtime.services", "runtime.topology",
    "runtime.targets[].name", "runtime.targets[].host",
    "runtime.targets[].label_en", "runtime.targets[].label_fr",
    "runtime.targets[].roles",
    "runtime.services[].name", "runtime.services[].image",
    "runtime.services[].ports", "runtime.services[].run_args",
    "runtime.services[].env", "runtime.services[].ready_tcp",
    "runtime.services[].ready_exec", "runtime.services[].ready_timeout",
    "runtime.services[].post_start", "runtime.services[].spawns",
    "validation.functional", "validation.security",
    "validation.persistence_after_reboot",
})

KNOWN_META_KEYS: frozenset[str] = frozenset({
    "schema_version",
    "repo", "infra", "learning", "sections", "teardown",
    "learning.portal_url",
    "learning.sync",
    "learning.sync.protocol", "learning.sync.api", "learning.sync.issuer",
    "learning.sync.oauth_domain", "learning.sync.client_id",
    "learning.sync.callback_url",
    "learning.sync.callback_port",
    "repo.id", "repo.category", "repo.title", "repo.blog_url", "repo.description",
    "repo.issues_url", "repo.solutions",
    "infra.provider", "infra.network", "infra.cidr", "infra.hosts", "infra.providers",
    "infra.bootstrap", "infra.optional_hosts",
    # 0.9.5 (issue #377) : démarrage des machines avec l'hôte, false par défaut.
    "infra.autostart",
    "infra.hosts[].name", "infra.hosts[].distro", "infra.hosts[].role",
    "infra.hosts[].ram_mb", "infra.hosts[].vcpu", "infra.hosts[].disk_gb",
    "infra.hosts[].extra_disk_gb", "infra.hosts[].ip",
    # 0.9.0 (issue #365) : même forme que infra.hosts.
    "infra.optional_hosts[].name", "infra.optional_hosts[].distro",
    "infra.optional_hosts[].role", "infra.optional_hosts[].ram_mb",
    "infra.optional_hosts[].vcpu", "infra.optional_hosts[].disk_gb",
    "infra.optional_hosts[].extra_disk_gb",
    "sections[].id", "sections[].title", "sections[].description", "sections[].labs",
})

#: Ce qu'un ``lab.<lang>.yaml`` peut porter. La surcharge vaut pour ``title``,
#: ``description`` et ``doc_url`` ; ``id`` est accepté parce qu'il nomme le lab
#: pour qui relit le fichier, et les 284 traductions des catalogues réels le
#: portent déjà. Tout autre champ y serait ignoré, ce qui est exactement le
#: défaut qu'on répare ailleurs.
KNOWN_LAB_LANG_KEYS: frozenset[str] = frozenset({
    "id", "title", "description",
    # 0.9.3 : la leçon jumelée existe dans chaque langue du site, à une URL qui
    # ne se déduit pas de l'autre.
    "doc_url",
    # 0.8.0 : les libellés des critères, appariés par `id` (comme les sections
    # d'un `meta.<lang>.yml`). 0.9.3 : leurs leçons aussi, pour la même raison
    # que `doc_url`. Rien d'autre d'un critère ne se traduit.
    "criteria", "criteria[].id", "criteria[].label", "criteria[].lessons",
})

#: Ce qu'un ``meta.<lang>.yml`` peut porter. ``sections[].id`` n'est pas une
#: traduction : c'est la clé d'appariement, sans laquelle la surcharge ne
#: saurait pas quelle section elle traduit.
KNOWN_META_LANG_KEYS: frozenset[str] = frozenset({
    "repo", "sections",
    "repo.title", "repo.description",
    "sections[].id", "sections[].title", "sections[].description",
})

_LAB_LANG = re.compile(r"^lab\.[a-z]{2}\.yaml$")
_META_LANG = re.compile(r"^meta\.[a-z]{2}\.yml$")


def _has_children(known: frozenset[str], prefix: str) -> bool:
    """Le contrat décrit-il quelque chose SOUS ``prefix`` ?

    Non veut dire « nœud opaque » : ses clés appartiennent au catalogue et
    aucune ne peut donc être inconnue. C'est le cas des mappings libres.
    """
    depart = f"{prefix}."
    return any(cle.startswith(depart) for cle in known)


def _unknown_paths(noeud: Any, known: frozenset[str], prefix: str = "") -> list[str]:
    """Les chemins pointés que ``noeud`` porte et que le contrat ne décrit pas."""
    trouves: list[str] = []
    if isinstance(noeud, dict):
        for cle, valeur in noeud.items():
            chemin = f"{prefix}.{cle}" if prefix else str(cle)
            if chemin not in known:
                trouves.append(chemin)
                continue  # inutile de fouiller sous une clé qui n'existe pas
            if _has_children(known, chemin) or _has_children(known, f"{chemin}[]"):
                trouves += _unknown_paths(valeur, known, chemin)
    elif isinstance(noeud, list):
        for element in noeud:
            if isinstance(element, dict):
                trouves += _unknown_paths(element, known, f"{prefix}[]")
    return trouves


def _suggestion(cle: str, known: frozenset[str]) -> str:
    """La clé connue la plus proche **au même niveau**, ou une chaîne vide.

    Chercher dans tout le contrat proposerait ``runtime.session`` pour un
    ``sesion`` écrit à la racine : une piste fausse coûte plus cher que pas
    de piste du tout.

    Le message qui l'emploie dit « la clé la plus proche est X », et non
    « voulais-tu écrire X ». La nuance est mesurée : ``title_en`` → ``title``
    (0,77) et ``hosts_required`` → ``snapshot_required`` (0,77) ont le même
    score, alors que la première est l'intention de l'auteur et la seconde
    une coïncidence. Aucun seuil ne les sépare ; énoncer un fait plutôt que
    prêter une intention reste vrai dans les deux cas.
    """
    prefixe, _sep, feuille = cle.rpartition(".")
    voisines = [
        candidate.rpartition(".")[2]
        for candidate in known
        if candidate.rpartition(".")[0] == prefixe
    ]
    proches = difflib.get_close_matches(feuille, voisines, n=1, cutoff=0.7)
    if not proches:
        return ""
    return f"{prefixe}.{proches[0]}" if prefixe else proches[0]


def _keyed_documents(root: Path) -> list[tuple[Path, frozenset[str]]]:
    """Chaque document du contrat, avec l'ensemble de clés qui le décrit."""
    documents: list[tuple[Path, frozenset[str]]] = []

    meta = root / "meta.yml"
    if meta.is_file():
        documents.append((meta, KNOWN_META_KEYS))
    documents += [
        (chemin, KNOWN_META_LANG_KEYS)
        for chemin in sorted(root.glob("meta.*.yml"))
        if _META_LANG.match(chemin.name)
    ]

    candidats: list[Path] = []
    if (root / "labs").exists():
        candidats += sorted((root / "labs").glob("**/*.yaml"))
    candidats += sorted(root.glob("tp-*/*.yaml"))
    for chemin in candidats:
        if chemin.name == "lab.yaml":
            documents.append((chemin, KNOWN_LAB_KEYS))
        elif _LAB_LANG.match(chemin.name):
            documents.append((chemin, KNOWN_LAB_LANG_KEYS))

    return documents


def validate_repo_fields(root: Path) -> ContractReport:
    """Les champs du dépôt que le parseur ne peut pas juger seul.

    Deux contrôles, et la même raison de vivre ici : le parseur du contrat v1 ne
    refuse pas un catalogue, il le charge. Ce qui se juge sans le refuser se dit
    donc à l'auteur, ici.

    **``repo.category``**, réclamée aux dépôts qui portent des labs, à eux seuls.

    Le parseur ne l'exige plus (issue #231) : ce champ ne sert qu'à donner sa
    ``section`` par défaut à un lab, et un dépôt qui ne provisionne que de
    l'infra n'en a aucun. Il devait pourtant inventer une valeur que rien ne
    lisait, et c'était la seule friction bloquante de cet usage.

    Le contrôle n'a pas disparu pour autant, il a simplement rejoint l'endroit
    qui sait répondre à la question « ce dépôt a-t-il des labs ». On compte les
    fichiers du disque plutôt que les labs chargés : un ``lab.yaml`` qui lève au
    parsing reste un lab que l'auteur a écrit, et son catalogue a donc bien
    besoin d'une catégorie.
    """
    report = ContractReport()
    meta = root / "meta.yml"
    if not meta.is_file():
        return report

    try:
        data = yaml.safe_load(meta.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError):
        # Illisible : `validate_schema_versions` le dit déjà, et le redire ici
        # n'ajouterait qu'une seconde ligne rouge pour une seule cause.
        return report
    if not isinstance(data, dict):
        return report

    report.issues += _anomalies_du_portail(data, meta)
    report.issues += _anomalies_du_socle(root, data, meta)
    report.issues += _anomalies_du_demontage(root, data, meta)
    report.issues += _anomalies_des_hotes(data, meta)

    repo = data.get("repo")
    if not isinstance(repo, dict) or str(repo.get("category") or "").strip():
        return report

    labs = compter_fichiers_labs(root)
    if labs:
        report.issues.append(ContractIssue(
            path=meta, key="category_absente_avec_labs", params={"labs": labs},
        ))
    return report


def _anomalies_des_hotes(data: dict[str, Any], meta: Path) -> list[ContractIssue]:
    """Un FQDN déclaré deux fois, dans ``infra.hosts`` ou ``infra.optional_hosts``.

    Les deux listes alimentent le même ``for_each`` Terraform, indexé par le
    nom : un doublon y fait échouer le plan, au premier ``provision``, sur un
    message qui ne nomme pas le ``meta.yml`` (issue #365). Le parseur, lui,
    reste tolérant : c'est un lint.
    """
    infra = data.get("infra")
    if not isinstance(infra, dict):
        return []
    vus: set[str] = set()
    doublons: list[str] = []
    for champ in ("hosts", "optional_hosts"):
        entrees = infra.get(champ)
        if not isinstance(entrees, list):
            continue
        for entree in entrees:
            nom = str(entree.get("name") or "") if isinstance(entree, dict) else ""
            if not nom:
                continue
            if nom in vus and nom not in doublons:
                doublons.append(nom)
            vus.add(nom)
    return [
        ContractIssue(path=meta, key="hote_en_double", params={"name": nom})
        for nom in doublons
    ]


def _anomalies_du_socle(
    root: Path, data: dict[str, Any], meta: Path
) -> list[ContractIssue]:
    """``infra.bootstrap`` désigne-t-il un fichier de ce catalogue ?

    Même règle que pour une fixture déclarée (issue #177), et pour la même
    raison : un socle déclaré et absent ne se voit qu'au premier `provision`, et
    le lab qui suit échoue alors sur une machine nue sans que rien nomme la
    cause. `provision` le refuse aussi (code 11), mais l'auteur du catalogue a
    droit de l'apprendre avant, en CI.
    """
    infra = data.get("infra")
    if not isinstance(infra, dict):
        return []
    declare = str(infra.get("bootstrap") or "").strip()
    if not declare:
        return []

    candidat = Path(declare)
    if candidat.is_absolute() or ".." in candidat.parts:
        return [ContractIssue(
            path=meta, key="bootstrap_hors_depot", params={"path": declare},
        )]
    if not (root / candidat).is_file():
        return [ContractIssue(
            path=meta, key="bootstrap_absent", params={"path": declare},
        )]
    return []


def _anomalies_du_demontage(
    root: Path, data: dict[str, Any], meta: Path
) -> list[ContractIssue]:
    """``teardown`` désigne-t-il un fichier de ce catalogue ?

    Même règle que ``infra.bootstrap`` : un démontage déclaré et absent ne se
    voit qu'au premier ``destroy``, quand les clusters sont déjà debout.
    """
    declare = str(data.get("teardown") or "").strip()
    if not declare:
        return []
    candidat = Path(declare)
    if candidat.is_absolute() or ".." in candidat.parts:
        return [ContractIssue(
            path=meta, key="teardown_hors_depot", params={"path": declare},
        )]
    if not (root / candidat).is_file():
        return [ContractIssue(
            path=meta, key="teardown_absent", params={"path": declare},
        )]
    return []


def _anomalies_du_portail(data: dict[str, Any], meta: Path) -> list[ContractIssue]:
    """``learning.portal_url`` respecte-t-elle la politique du portail ?

    Le contrôle est **syntaxique et de politique, jamais réseau** : rien ne
    résout le nom ni ne frappe la page. Sinon un catalogue ferait émettre une
    requête depuis la CI de son auteur vers l'adresse de son choix, et
    `validate-structure` deviendrait l'outil de cette requête.

    Un portail absent n'est pas une anomalie : c'est le cas par défaut.
    """
    learning = data.get("learning")
    if not isinstance(learning, dict):
        # Un `learning:` qui n'est pas un mapping est déjà dit par le parseur,
        # via `as_mapping`. Le redire ici doublerait la ligne rouge.
        return []
    declaree = str(learning.get("portal_url") or "").strip()
    if not declaree:
        return []

    try:
        url_de_portail(declaree, champ="learning.portal_url")
    except URLRefusee as refus:
        # Deux formes de la même raison : `reason_key` ne bouge ni avec la
        # langue ni avec la formulation — c'est sur elle qu'une intégration
        # filtre — et `reason` est la phrase que l'auteur lit.
        return [ContractIssue(
            path=meta, key="portail_refuse",
            params={
                "reason_key": refus.cle,
                "reason": _(refus.cle, **refus.params),
            },
        )]
    return []


def validate_unknown_keys(root: Path) -> ContractReport:
    """Signale toute clé qu'aucun champ du contrat ne décrit.

    Parcourt les quatre familles de documents du contrat — ``meta.yml``,
    ``lab.yaml`` et leurs fichiers de traduction — et confronte chaque chemin
    pointé à l'ensemble connu. Un document illisible n'est **pas** rapporté
    ici : ce n'est pas le sujet de ce contrôle, et les autres le signalent.

    Le moteur, lui, continue d'ignorer ces clés sans broncher : c'est une
    garantie du contrat v1, et ce contrôle est un lint, pas le parseur.
    """
    report = ContractReport()

    for chemin, connues in _keyed_documents(root):
        try:
            data = yaml.safe_load(chemin.read_text(encoding="utf-8"))
        except (OSError, yaml.YAMLError):
            continue
        if not isinstance(data, dict):
            continue
        for inconnue in sorted(set(_unknown_paths(data, connues))):
            proche = _suggestion(inconnue, connues)
            report.issues.append(ContractIssue(
                path=chemin,
                key="unknown_key_suggest" if proche else "unknown_key",
                params={"field": inconnue, "suggestion": proche},
            ))

    return report
