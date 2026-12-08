"""Modèle de données principal : LabDefinition."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any

import yaml

from ._contract import (
    LabYamlError,
    as_argv,
    as_argv_list,
    as_int,
    as_mapping,
    as_mapping_list,
    as_str_list,
)
from .runtime import RuntimeConfig, RuntimeType, Service, Target
from .schema_version import DEFAULT_SCHEMA_VERSION, read_schema_version

#: Les trois politiques d'affichage d'un `check`, de la plus bavarde à la plus
#: sobre : le message complet de l'auteur, sa première ligne, ou le seul verdict.
FEEDBACK_POLICIES: tuple[str, ...] = ("full", "first-line", "verdict")

#: Les deux états de publication d'un lab. ``published`` est le défaut : un
#: catalogue écrit avant l'apparition du champ ne change pas.
LAB_STATUSES: tuple[str, ...] = ("published", "draft")


@dataclass(frozen=True)
class CollectorSpec:
    """Un collecteur de la validation protégée (ADR-0015, POC).

    Il dit ce que le moteur lit et envoie au serveur, et rien d'autre. Ignoré
    tant que le catalogue ne déclare pas ``learning.protected``.
    """

    id: str
    kind: str
    root: str = "workdir"
    path: str = ""
    """Pour `kind: content` : le fichier à envoyer, relatif à `root`."""


def _chemin_de_contenu(entree: dict[str, object], lab_yaml: Path) -> str:
    """Le `path` d'un collecteur `content` : un fichier, jamais hors de la racine."""
    chemin = PurePosixPath(str(entree.get("path") or ""))
    if not chemin.parts or chemin.is_absolute() or ".." in chemin.parts:
        raise LabYamlError(f"{lab_yaml}: a content collector needs a relative path without '..'")
    return chemin.as_posix()


def _lire_collecte(valeur: object, lab_yaml: Path) -> tuple[CollectorSpec, ...]:
    """``collect:``, ou un tuple vide. Une entrée mal formée lève ``ValueError``."""
    if valeur is None:
        return ()
    if not isinstance(valeur, list):
        raise LabYamlError(f"{lab_yaml}: collect must be a list")
    sortie = []
    for entree in valeur:
        if not isinstance(entree, dict) or not entree.get("id") or not entree.get("kind"):
            raise LabYamlError(f"{lab_yaml}: each collect entry needs an id and a kind")
        sortie.append(CollectorSpec(
            id=str(entree["id"]), kind=str(entree["kind"]),
            root=str(entree.get("root") or "workdir"),
            path=_chemin_de_contenu(entree, lab_yaml) if entree["kind"] == "content" else "",
        ))
    return tuple(sortie)


@dataclass(frozen=True)
class CriterionDecl:
    """Un critère que l'auteur du lab nomme, et les tests qui le composent.

    ``id`` est l'identifiant stable exporté (``[\\w.:\\[\\]-]{1,128}``),
    ``tests`` les NOMS DE FONCTION de test (sans chemin ni cas paramétré) qu'il
    regroupe, ``label`` son libellé dans la langue demandée (anglais par défaut,
    surchargé par ``lab.<lang>.yaml``), vide si l'auteur n'en a pas écrit.
    """

    id: str
    tests: tuple[str, ...] = ()
    label: str = ""
    lessons: tuple[str, ...] | None = None
    """Les leçons du site où réviser ce critère, ou ``None`` si l'auteur n'en
    déclare pas. Une liste vide déclarée (``lessons: []``) reste ``()`` pour que
    `validate-structure` la refuse. Le moteur ne les affiche ni ne les exporte
    jamais : c'est le site qui les lit dans le catalogue."""


@dataclass
class ValidationConfig:
    functional: bool = True
    security: bool = False
    persistence_after_reboot: bool = False


def _charger_document(lab_yaml: Path) -> dict[str, Any]:
    """Le `lab.yaml` chargé, et la garantie que c'est bien un mapping.

    Un fichier vide ou réduit à des commentaires donne `None` ; une racine en
    liste ou en scalaire donne une `list` ou un `int`. Sans ce garde-fou,
    l'accès suivant lèverait `AttributeError`, hors du contrat que
    `discovery/scanner.py` rattrape : le lab ferait planter la CLI au lieu
    d'être écarté avec un avertissement.
    """
    with lab_yaml.open(encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    if not isinstance(data, dict):
        raise LabYamlError(
            f"{lab_yaml}: le document doit être un mapping YAML "
            f"(reçu : {type(data).__name__})."
        )
    return data


def langues_traduites(lab_yaml: Path) -> tuple[str, ...]:
    """Les langues pour lesquelles un ``lab.<lang>.yaml`` existe, ``en`` exclu.

    ``lab.yaml`` porte l'anglais : un ``lab.en.yaml`` ne serait jamais lu.
    Sert à `validate-structure`, qui doit contrôler aussi les URL qu'une
    traduction substitue, et pas seulement celles du fichier anglais.
    """
    langues = {
        p.name[len("lab."):-len(".yaml")]
        for p in lab_yaml.parent.glob("lab.*.yaml")
        if re.fullmatch(r"lab\.[a-z]{2}\.yaml", p.name)
    }
    langues.discard("en")
    return tuple(sorted(langues))


@dataclass(frozen=True)
class _CritereTraduit:
    """Ce qu'un ``lab.<lang>.yaml`` surcharge d'un critère : libellé et leçons."""

    label: str | None = None
    lessons: list[Any] | None = None


def _criteres_traduits(lab_yaml: Path, lang: str) -> dict[str, _CritereTraduit]:
    """Les libellés et les leçons de critères de `lab.<lang>.yaml`, appariés par ``id``.

    Même patron que les champs traduits : un fichier absent ou illisible est
    avalé, l'anglais reste. Seuls ``id`` (clé d'appariement), ``label`` et
    ``lessons`` sont lus ; tout autre champ d'une data est ignoré. Les leçons
    se traduisent parce qu'une leçon du site existe dans chaque langue, à une
    URL qui ne se déduit pas de l'autre.
    """
    if not lang or lang == "en":
        return {}
    fichier = lab_yaml.parent / f"lab.{lang[:2].lower()}.yaml"
    try:
        with fichier.open(encoding="utf-8") as fh:
            data = yaml.safe_load(fh)
    except (OSError, yaml.YAMLError):
        return {}
    if not isinstance(data, dict) or not isinstance(data.get("criteria"), list):
        return {}
    traduits: dict[str, _CritereTraduit] = {}
    for c in data["criteria"]:
        if not isinstance(c, dict) or "id" not in c:
            continue
        label = str(c["label"]) if c.get("label") else None
        lessons = c["lessons"] if isinstance(c.get("lessons"), list) else None
        if label is not None or lessons is not None:
            traduits[str(c["id"])] = _CritereTraduit(label=label, lessons=lessons)
    return traduits


def _lire_validation(data: dict[str, Any], lab_yaml: Path) -> ValidationConfig:
    """Le bloc `validation:`, purement déclaratif."""
    validation_data = as_mapping(data.get("validation"), "validation", lab_yaml)
    return ValidationConfig(
        functional=validation_data.get("functional", True),
        security=validation_data.get("security", False),
        persistence_after_reboot=validation_data.get("persistence_after_reboot", False),
    )


def _lire_section(data: dict[str, Any]) -> str | None:
    """La section déclarée, ou ``None``, sentinelle de « non déclarée »."""
    section_raw = data.get("section")
    return str(section_raw) if section_raw is not None else None


def _lire_criteres(
    data: dict[str, Any], lab_yaml: Path, lang: str
) -> tuple[CriterionDecl, ...]:
    """Le bloc `criteria:`. Les anomalies de FOND (id invalide, test inconnu) se
    disent à l'auteur par `validate-structure`, jamais en écartant le lab."""
    traduits = _criteres_traduits(lab_yaml, lang)
    criteres: list[CriterionDecl] = []
    for idx, c in enumerate(as_mapping_list(data.get("criteria"), "criteria", lab_yaml)):
        if "id" not in c:
            raise LabYamlError(f"{lab_yaml}: criteria[{idx}] doit contenir 'id'.")
        identifiant = str(c["id"])
        traduit = traduits.get(identifiant, _CritereTraduit())
        lecons = traduit.lessons if traduit.lessons is not None else c.get("lessons")
        criteres.append(CriterionDecl(
            id=identifiant,
            tests=tuple(as_str_list(c.get("tests"), f"criteria[{idx}].tests", lab_yaml)),
            label=traduit.label if traduit.label is not None else str(c.get("label") or ""),
            lessons=(
                tuple(as_str_list(lecons, f"criteria[{idx}].lessons", lab_yaml))
                if "lessons" in c or traduit.lessons is not None else None
            ),
        ))
    return tuple(criteres)


def _fusionner_la_traduction(
    data: dict[str, Any], lab_yaml: Path, lang: str, traduisibles: tuple[str, ...]
) -> None:
    """Applique `lab.<lang>.yaml` sur les seuls champs traduisibles.

    Une traduction illisible est **avalée volontairement** : elle ne doit pas
    faire disparaître un lab du catalogue. L'original reste affiché, dans sa
    langue, ce qui est très préférable à un lab absent de `list-labs` sans
    que rien ne le dise.
    """
    if not lang or lang == "en":
        return
    fichier = lab_yaml.parent / f"lab.{lang[:2].lower()}.yaml"
    if not fichier.exists():
        return
    try:
        with fichier.open(encoding="utf-8") as fh:
            traduction = yaml.safe_load(fh)
    except yaml.YAMLError:
        return
    if not isinstance(traduction, dict):
        return
    for cle in traduisibles:
        if cle in traduction:
            data[cle] = traduction[cle]


def _lire_targets(runtime_data: dict[str, Any], lab_yaml: Path) -> list[Target]:
    """Les cibles déclarées, chacune nommée et rattachée à un hôte."""
    targets: list[Target] = []
    for idx, t in enumerate(
        as_mapping_list(runtime_data.get("targets"), "runtime.targets", lab_yaml)
    ):
        if "name" not in t or "host" not in t:
            raise LabYamlError(
                f"{lab_yaml}: runtime.targets[{idx}] doit contenir 'name' et 'host'."
            )
        roles = as_mapping(t.get("roles"), f"runtime.targets[{idx}].roles", lab_yaml)
        targets.append(Target(
            name=str(t["name"]),
            host=str(t["host"]),
            label_en=str(t.get("label_en", "")),
            label_fr=str(t.get("label_fr", "")),
            roles={str(k): str(v) for k, v in roles.items()},
        ))
    return targets


def _lire_services(runtime_data: dict[str, Any], lab_yaml: Path) -> list[Service]:
    """Les conteneurs dont le lab a besoin, image et nom obligatoires.

    dsoxlab lance l'image que le lab déclare : aucun nom de produit n'a sa
    place ici, c'est l'invariant d'agnosticisme du contrat.
    """
    services: list[Service] = []
    for idx, s in enumerate(
        as_mapping_list(runtime_data.get("services"), "runtime.services", lab_yaml)
    ):
        if "name" not in s or "image" not in s:
            raise LabYamlError(
                f"{lab_yaml}: runtime.services[{idx}] doit contenir 'name' et 'image'."
            )
        prefixe = f"runtime.services[{idx}]"
        env = as_mapping(s.get("env"), f"{prefixe}.env", lab_yaml)
        services.append(Service(
            name=str(s["name"]),
            image=str(s["image"]),
            ports=as_str_list(s.get("ports"), f"{prefixe}.ports", lab_yaml),
            run_args=as_str_list(s.get("run_args"), f"{prefixe}.run_args", lab_yaml),
            env={str(k): str(v) for k, v in env.items()},
            ready_tcp=as_int(s.get("ready_tcp"), 0, f"{prefixe}.ready_tcp", lab_yaml),
            ready_exec=as_argv(s.get("ready_exec"), f"{prefixe}.ready_exec", lab_yaml),
            ready_timeout=as_int(
                s.get("ready_timeout"), 90, f"{prefixe}.ready_timeout", lab_yaml
            ),
            post_start=as_argv_list(
                s.get("post_start"), f"{prefixe}.post_start", lab_yaml
            ),
            spawns=as_str_list(s.get("spawns"), f"{prefixe}.spawns", lab_yaml),
        ))
    return services


def _lire_runtime(data: dict[str, Any], lab_yaml: Path) -> RuntimeConfig:
    """Le bloc `runtime:`, cibles et services compris.

    `runtime: vm` au lieu du bloc `runtime:\\n  type: vm` est la faute la plus
    naturelle du contrat : elle donne une chaîne, pas un mapping, et c'est
    `as_mapping` qui le dit en nommant le champ.
    """
    runtime_data = as_mapping(data.get("runtime"), "runtime", lab_yaml)
    return RuntimeConfig(
        type=RuntimeType(runtime_data.get("type", "shell")),
        targets=_lire_targets(runtime_data, lab_yaml),
        default=str(runtime_data.get("default", "")),
        snapshot_required=bool(runtime_data.get("snapshot_required", False)),
        session=str(runtime_data.get("session", "target")),
        workdir=runtime_data.get("workdir", "challenge/work"),
        fixtures=as_str_list(runtime_data.get("fixtures"), "runtime.fixtures", lab_yaml),
        topology=runtime_data.get("topology", "local"),
        services=_lire_services(runtime_data, lab_yaml),
    )


@dataclass
class LabDefinition:
    id: str
    title: str
    level: str
    skills: list[str]
    runtime: RuntimeConfig
    distros: list[str]
    doc_url: str
    validation: ValidationConfig
    path: Path = field(default_factory=Path)

    section: str | None = None
    """Section déclarée par le ``lab.yaml``, ou ``None`` s'il n'en déclare pas.

    La sentinelle est ``None``, jamais un nom de domaine. Le défaut était
    ``"linux"``, ce qui rendait « non déclaré » et « déclaré à linux »
    indiscernables : un lab qui écrivait ``section: linux`` dans un catalogue
    d'une autre catégorie voyait sa déclaration écrasée en silence, et le
    moteur portait un nom de domaine dans son code.

    ``discovery/scanner.py`` remplace la sentinelle par ``repo.category`` (ou
    par la section inférée du chemin en mode legacy). Elle ne survit donc que
    pour un lab qu'aucune des deux règles ne rattache."""

    description: str = ""
    track: list[str] = field(default_factory=list)
    difficulty: str = "beginner"
    estimated_time: str = "30m"
    certification_tags: list[str] = field(default_factory=list)

    prerequisites: list[str] = field(default_factory=list)
    """Identifiants des labs que celui-ci suppose déjà joués.

    ``doc_url`` dit quelle leçon un lab éprouve, et c'est exactement ce qu'il
    faut pour un micro-lab : une compétence, une leçon, un jumelage
    vérifiable. Un **capstone** n'entre pas dans ce moule — il croise sept
    sujets et ne peut en nommer qu'un, si bien qu'un lecteur du catalogue
    conclut qu'il porte sur le dépannage alors qu'il exige aussi de corriger
    une réserve CPU et d'exposer un service.

    Une liste de ``doc_url`` répondrait à moitié : elle dirait « ce lab éprouve
    ces sept leçons », ce qui est vrai et peu utile. Les prérequis disent
    l'**ordre**, qui est la vraie information — et un site qui consomme le
    catalogue peut alors proposer le capstone à la fin d'un chapitre au lieu de
    le noyer dans une liste.

    Les identifiants sont ceux d'autres labs du même catalogue.
    ``validate-structure`` vérifie qu'ils existent : un prérequis qui nomme un
    lab absent est exactement le genre d'erreur qu'un auteur ne voit jamais."""

    transfer_of: str | None = None
    """L'identifiant du lab d'origine dont celui-ci est une variante de transfert.

    ``None`` si ``transfer_of:`` est absent. La valeur est conservée telle quelle
    (mise en chaîne si l'auteur a écrit autre chose) pour que `validate-structure`
    la signale : une forme invalide, une cible absente, un lab qui se cible
    lui-même ou une chaîne de variantes. Le moteur ne décide rien d'autre : une
    variante garde son identifiant, ses résultats et son score, et la relation
    ne transforme aucun lab guidé en preuve."""

    schema_version: int = DEFAULT_SCHEMA_VERSION
    """Version du contrat d'entrée que ce ``lab.yaml`` déclare respecter.

    Absent du fichier = 1, la seule valeur possible aujourd'hui. Voir
    :mod:`dsoxlab.models.schema_version`."""

    lab_type: str = "lab"
    """Ce que ce lab est : ``lab``, ``challenge``, ``capstone`` ou ``validation``.

    Les trois premiers supposent un **apprenant qui fait**, et se distinguent
    par leur ampleur. Le quatrième non : un ``validation`` est une suite
    d'assertions qui défend les faits publiés par un guide. Un test rouge y
    signale un guide à rafraîchir, pas un apprenant en faute — et tout ce qui
    mesure une personne perd alors son objet. Voir :attr:`is_exercise`."""

    exam_passing_score: int = 0

    exam_blocking_checks: tuple[str, ...] = ()
    """Les contrôles qu'aucun total ne compense.

    Une épreuve annonce souvent une exigence « critique » : perdre la donnée,
    laisser fuiter le secret, couper l'accès. Sans ce champ, le moteur n'en
    savait rien, et une épreuve dont SEUL ce contrôle échouait était reçue,
    parce que quatre contrôles sur cinq donnent 80 et que le seuil est à 75.

    Les noms sont ceux des fonctions de test, sans le chemin : le moteur les
    compare aux tests que pytest a déclarés en échec. Un nom qui ne correspond
    à aucun test est refusé par `validate-structure`, sans quoi un test renommé
    désarmerait son exigence en silence.
    """

    """Pourcentage du barème à atteindre pour réussir, ou 0 s'il n'y a pas de seuil.

    Un ``lab_type: capstone`` est un examen blanc, et un examen sans seuil de
    réussite n'en est pas un : onze labs d'examen déclaraient ce champ, aucun
    ne le posait. ``submit`` en rend désormais un verdict et ``scores``
    l'affiche.

    Un **pourcentage**, pas un nombre de points : le barème d'un lab est celui
    de son ``challenge/hints.yaml`` (100 par défaut, mais libre), et un seuil
    en points absolus voudrait dire autre chose d'un lab à l'autre."""

    criteria: tuple[CriterionDecl, ...] = ()
    """Les critères que l'auteur déclare (``criteria:``), vides par défaut.

    Sans déclaration, chaque test est son propre critère. Avec : les tests d'un
    critère déclaré se regroupent sous son ``id``, et c'est cet identifiant que
    l'export porte."""

    feedback: str | None = None
    """Ce que ``feedback:`` déclare, tel quel (``None`` si absent).

    Une valeur hors de :data:`FEEDBACK_POLICIES` est conservée pour que
    ``validate-structure`` la signale ; l'exécution, elle, applique le défaut.
    Voir :attr:`feedback_policy`."""

    collect: tuple[CollectorSpec, ...] = ()
    """Les collecteurs de la validation protégée (``collect:``), vides par défaut."""

    status: str = "published"
    """L'état de publication déclaré par ``status:``, tel quel.

    ``published`` par défaut. ``draft`` retire le lab de ce qu'un apprenant
    parcourt (``list-labs``, ``next``, ``course``, ``progress``) et de ce qui
    quitte la machine (``export``, ``push``), sans l'empêcher d'être joué par
    son identifiant. Une valeur hors de :data:`LAB_STATUSES` est conservée pour
    que ``validate-structure`` la signale, et se comporte comme le défaut,
    exactement comme ``feedback``. Voir :attr:`is_draft`."""

    bloc: int = 0               # bloc number 1-8; 0 = unassigned
    bloc_order: int = 0         # position within the bloc; 0 = unassigned
    bloc_name: str = ""         # nom lisible du bloc (section meta.yml), ex. "Fondamentaux (l1)"

    # Champs traduisibles, surchargés par lab.<lang>.yaml quand il existe.
    # `doc_url` en fait partie (0.9.3) : la leçon jumelée existe dans chaque
    # langue du site, à une URL qui ne se déduit pas de l'autre. `lab.yaml`
    # porte l'URL anglaise, `lab.fr.yaml` la française, comme pour `title`.
    _TRANSLATABLE = ("title", "description", "doc_url")

    @property
    def is_exercise(self) -> bool:
        """Ce lab mesure-t-il quelqu'un ?

        La question commande tout ce qui suit un ``check`` : une note dans la
        base, une place dans la progression, un indice facturé. Pour un
        ``lab_type: validation``, la réponse est non, et ce n'est pas un détail
        de présentation — inscrire un score reviendrait à noter un **guide**,
        et la progression mesurerait une avancée qui n'existe pas.

        Une propriété plutôt qu'un test d'égalité répété : le jour où une
        cinquième forme apparaît, c'est ici qu'on tranche, et nulle part
        ailleurs.
        """
        return self.lab_type != "validation"

    @property
    def is_draft(self) -> bool:
        """Ce lab est-il un brouillon, donc hors du parcours de l'apprenant ?

        Seule la valeur exacte ``draft`` compte : une valeur inconnue suit le
        défaut (``published``) et ``validate-structure`` la signale.
        """
        return self.status == "draft"

    @property
    def is_offered(self) -> bool:
        """Ce lab entre-t-il dans le parcours d'un apprenant ?

        Oui s'il mesure quelqu'un (:attr:`is_exercise`) et s'il est publié
        (pas :attr:`is_draft`). C'est la question que posent ``next``,
        ``progress`` et ``start`` : un lab ``validation`` ne s'y achève jamais,
        un brouillon n'y est pas encore.
        """
        return self.is_exercise and not self.is_draft

    @property
    def feedback_policy(self) -> str:
        """Ce que ``check`` montre d'un critère raté : la politique EFFECTIVE.

        Déclarée par ``feedback:`` quand sa valeur est connue. Sinon selon ce
        que le lab EST : une épreuve (``capstone``, ou tout lab qui porte un
        ``exam_passing_score``) ne dit que le verdict ; un ``challenge`` montre
        la première ligne du message de l'auteur, de quoi chercher sans donner
        le geste ; un ``lab`` montre tout, puisqu'il enseigne.
        """
        if self.feedback in FEEDBACK_POLICIES:
            return self.feedback
        if self.lab_type == "capstone" or self.exam_passing_score > 0:
            return "verdict"
        if self.lab_type == "challenge":
            return "first-line"
        return "full"

    def libelle_de_critere(self, identifiant: str) -> str | None:
        """Le libellé écrit par l'auteur pour ce critère, ou ``None``."""
        for declare in self.criteria:
            if declare.id == identifiant:
                return declare.label or None
        return None

    @classmethod
    def from_yaml(cls, lab_yaml: Path, lang: str = "en") -> LabDefinition:
        """Load a LabDefinition from a lab.yaml file.

        If ``lang`` != "en" and a ``lab.<lang>.yaml`` file exists in the same
        directory, translatable fields (title, description, doc_url, and the
        label and lessons of each criterion) are overridden by that file.

        Raises:
            LabYamlError: le fichier sort du contrat. Le message n'est
                **jamais affiché** : ``discovery/scanner.py`` est le seul
                appelant, il écarte le lab et journalise la raison. Il reste
                donc technique et non traduit, à la différence de ce que lève
                la lecture d'un ``meta.yml``. Voir :class:`._contract.LabYamlError`.
        """
        data = _charger_document(lab_yaml)

        # AVANT toute autre lecture : si le fichier annonce une version du
        # contrat que ce dsoxlab ne connaît pas, aucun de ses champs n'a de
        # sens ici. Échouer sur `schema_version` nomme la vraie cause ; échouer
        # trois champs plus loin enverrait l'auteur corriger un champ correct.
        schema_version = read_schema_version(data, lab_yaml)
        _fusionner_la_traduction(data, lab_yaml, lang, cls._TRANSLATABLE)
        runtime = _lire_runtime(data, lab_yaml)

        # `None`, pas une chaîne, quand la clé est absente : c'est ce qui
        # distingue « non déclaré » de « déclaré », y compris quand la valeur
        # déclarée est le nom d'un domaine.
        section = _lire_section(data)

        validation = _lire_validation(data, lab_yaml)

        return cls(
            schema_version=schema_version,
            id=data["id"],
            title=data["title"],
            level=data["level"],
            skills=as_str_list(data.get("skills"), "skills", lab_yaml),
            runtime=runtime,
            distros=as_str_list(data.get("distros"), "distros", lab_yaml),
            doc_url=data.get("doc_url", ""),
            validation=validation,
            path=lab_yaml.parent,
            section=section,
            description=data.get("description", ""),
            track=as_str_list(data.get("track"), "track", lab_yaml),
            difficulty=data.get("difficulty", "beginner"),
            estimated_time=data.get("estimated_time", "30m"),
            certification_tags=as_str_list(
                data.get("certification_tags"), "certification_tags", lab_yaml
            ),
            prerequisites=as_str_list(
                data.get("prerequisites"), "prerequisites", lab_yaml
            ),
            transfer_of=None if data.get("transfer_of") is None else str(data["transfer_of"]),
            lab_type=data.get("lab_type", "lab"),
            exam_passing_score=as_int(
                data.get("exam_passing_score"), 0, "exam_passing_score", lab_yaml
            ),
            # `as_str_list` et non une compréhension : un `42` ici levait un
            # TypeError, qui n'est pas dans le contrat du parseur
            # (KeyError, ValueError, YAMLError), donc il faisait planter la CLI
            # au lieu de sauter le lab avec un avertissement. Et une chaîne
            # était silencieusement éclatée en caractères, ce qui est pire
            # qu'une erreur : l'exigence devenait une liste de lettres qui ne
            # bloquait rien.
            exam_blocking_checks=tuple(as_str_list(
                data.get("exam_blocking_checks"), "exam_blocking_checks", lab_yaml
            )),
            criteria=_lire_criteres(data, lab_yaml, lang),
            collect=_lire_collecte(data.get("collect"), lab_yaml),
            feedback=None if data.get("feedback") is None else str(data["feedback"]),
            status=(
                "published" if data.get("status") is None else str(data["status"])
            ),
            bloc=as_int(data.get("bloc"), 0, "bloc", lab_yaml),
            bloc_order=as_int(data.get("bloc_order"), 0, "bloc_order", lab_yaml),
        )
