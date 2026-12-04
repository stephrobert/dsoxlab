"""Modèle des métadonnées de dépôt fournisseur (meta.yml racine).

Le meta.yml racine est le contrat déclaratif que chaque dépôt fournisseur
de labs (linux-training, ansible-training, kubernetes-training…) doit
respecter pour être pilotable par dsoxlab.

Schéma :

    repo:
      id: <slug>                     # required
      category: <linux|ansible|...>  # required
      title: <human-readable>
      blog_url: <url>
      description: |
        <paragraphe>

    infra:                           # optional — required pour runtime: kvm
      network: <libvirt-network>
      cidr: <CIDR>
      hosts:
        - { name: <fqdn>, ip: <ip>, distro: <slug>, role: <slug>,
            ram_mb: <int>, vcpu: <int>, disk_gb: <int> }

    sections:                        # optional — pilote l'ordre dans list-labs
      - id: <slug>
        title: <human-readable>
        description: <courte>
        labs:
          - <chemin-relatif-depuis-labs/>

Un ``meta.<lang>.yml`` posé à côté surcharge les titres et descriptions dans
cette langue — même convention que ``lab.<lang>.yaml``. Voir
:func:`_apply_translation`.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from ._contract import (
    ContractError,
    as_int,
    as_mapping,
    as_mapping_list,
    as_str_list,
)
from .schema_version import DEFAULT_SCHEMA_VERSION, read_schema_version

#: Champs qu'un ``meta.<lang>.yml`` peut surcharger, et eux seuls.
#:
#: Le contrat traduit **par fichier** : ``lab.fr.yaml`` à côté de ``lab.yaml``,
#: ``course.fr.yaml`` à côté de ``course.yaml``. Le ``meta.yml`` était le seul
#: document sans équivalent, d'où les ``title_en`` / ``description_en``
#: apparus dans un catalogue — écrits par un auteur, lus par personne. La
#: surcharge par fichier est le mécanisme cohérent avec le reste du contrat ;
#: un suffixe de langue par champ ne l'aurait pas été, et aurait grandi d'une
#: colonne à chaque langue.
_TRANSLATABLE_REPO = ("title", "description")
_TRANSLATABLE_SECTION = ("title", "description")


def _apply_translation(data: dict[str, Any], meta_path: Path, lang: str) -> None:
    """Fusionne ``meta.<lang>.yml`` dans ``data``, sur place.

    Même contrat que ``lab.<lang>.yaml`` : le fichier de base est l'anglais,
    la surcharge ne porte que sur les champs traduisibles, et tout le reste y
    est ignoré. Un fichier de traduction illisible ne fait jamais échouer la
    lecture du catalogue — on garde les valeurs de base, comme pour un lab.

    Les sections sont appariées par ``id``, jamais par position : une section
    insérée dans ``meta.yml`` décalerait sinon toutes les traductions
    suivantes, en silence et sans qu'aucun contrôle ne puisse le voir.
    """
    if not lang or lang == "en":
        return
    overrides = _lire_la_traduction(meta_path.parent / f"meta.{lang[:2].lower()}.yml")
    if overrides is None:
        return
    _surcharger_le_depot(data, overrides)
    _surcharger_les_sections(data, overrides)


def _lire_la_traduction(chemin: Path) -> dict[str, Any] | None:
    """Le document de traduction, ou ``None`` s'il n'y a rien d'exploitable.

    Absent, illisible, ou d'une forme inattendue : les trois donnent la même
    réponse, parce qu'ils appellent le même geste. Un catalogue ne doit jamais
    devenir illisible parce que sa traduction l'est.
    """
    if not chemin.is_file():
        return None
    try:
        overrides = yaml.safe_load(chemin.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError):
        return None
    return overrides if isinstance(overrides, dict) else None


def _surcharger_le_depot(data: dict[str, Any], overrides: dict[str, Any]) -> None:
    base = data.get("repo")
    traduit = overrides.get("repo")
    if not isinstance(base, dict) or not isinstance(traduit, dict):
        return
    for champ in _TRANSLATABLE_REPO:
        if champ in traduit:
            base[champ] = traduit[champ]


def _surcharger_les_sections(data: dict[str, Any], overrides: dict[str, Any]) -> None:
    """Appariement par ``id``, jamais par position.

    Une section insérée dans ``meta.yml`` décalerait sinon toutes les
    traductions suivantes, en silence : les titres se poseraient sur les
    mauvaises sections, et aucun contrôle ne pourrait le voir.
    """
    base_sections = data.get("sections")
    over_sections = overrides.get("sections")
    if not isinstance(base_sections, list) or not isinstance(over_sections, list):
        return
    traductions = {
        str(s["id"]): s
        for s in over_sections
        if isinstance(s, dict) and s.get("id") is not None
    }
    for section in base_sections:
        if not isinstance(section, dict):
            continue
        traduite = traductions.get(str(section.get("id")))
        if traduite is None:
            continue
        for champ in _TRANSLATABLE_SECTION:
            if champ in traduite:
                section[champ] = traduite[champ]


def _host_definition(
    h: dict[str, Any], champ: str, meta_path: Path, *, optional: bool = False
) -> HostDefinition:
    """Une entrée de ``infra.hosts`` ou de ``infra.optional_hosts``, même forme."""
    return HostDefinition(
        name=str(h["name"]),
        # `or ""` plutôt que le défaut de .get() : une clé présente mais vide
        # rend None, que str() transformerait en "None". ip est legacy/optionnel
        # — calculé par Terraform en MVP.
        ip=str(h.get("ip") or ""),
        distro=str(h.get("distro") or ""),
        role=str(h.get("role") or ""),
        ram_mb=as_int(h.get("ram_mb"), 1024, f"{champ}[].ram_mb", meta_path),
        vcpu=as_int(h.get("vcpu"), 1, f"{champ}[].vcpu", meta_path),
        disk_gb=as_int(h.get("disk_gb"), 10, f"{champ}[].disk_gb", meta_path),
        extra_disk_gb=as_int(
            h.get("extra_disk_gb"), 0, f"{champ}[].extra_disk_gb", meta_path
        ),
        optional=optional,
    )


def _provider_overrides(value: object, meta_path: Path) -> dict[str, dict[str, Any]]:
    """Valide ``infra.providers`` : un mapping provider → mapping d'overrides."""
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise ContractError(
            meta_path, "infra.providers", "contract_field_not_mapping",
            got=type(value).__name__,
        )
    overrides: dict[str, dict[str, Any]] = {}
    for name, cfg in value.items():
        if cfg is None:
            overrides[str(name)] = {}
        elif isinstance(cfg, dict):
            overrides[str(name)] = dict(cfg)
        else:
            raise ContractError(
                meta_path, f"infra.providers.{name}", "contract_field_not_mapping",
                got=type(cfg).__name__,
            )
    return overrides


class ProviderUnresolved(ValueError):
    """Aucun provider d'infrastructure n'est résolu pour ce dépôt.

    Levée par :meth:`InfraDefinition.require_provider` quand une commande
    a besoin d'un provider alors que le ``meta.yml`` en déclare plusieurs
    sans qu'aucun ne soit actif (ou n'en déclare aucun).

    Ne porte **aucun texte destiné à l'utilisateur** : le modèle reste
    agnostique de la langue. La CLI catche cette exception et compose le
    message traduit à partir de ``candidates``.
    """

    def __init__(self, candidates: list[str]) -> None:
        self.candidates = candidates
        super().__init__(
            f"provider unresolved (candidates={candidates or 'none'})"
        )


def _provider_du_catalogue(
    infra_data: dict[str, Any],
    *,
    context_provider: str | None,
    meta_path: Path,
) -> tuple[str, list[str]]:
    """Le provider d'un catalogue, ou aucun s'il n'a pas de bloc ``infra:``.

    Sans bloc ``infra:``, aucun lab ne monte de machine (tout en ``shell``,
    comme une salle de formation sous WSL2) : lui prêter ``kvm`` faisait parler
    d'hyperviseur à des postes qui n'en auront jamais. Le défaut ``kvm`` reste
    celui d'un bloc ``infra:`` qui omet ``provider``.
    """
    if not infra_data:
        return "", []
    return _resolve_provider(
        infra_data.get("provider", "kvm"),
        context_provider=context_provider,
        meta_path=meta_path,
    )


def _resolve_provider(
    raw_provider: object,
    *,
    context_provider: str | None,
    meta_path: Path,
) -> tuple[str, list[str]]:
    """Résout le provider courant à partir de ``meta.yml: infra.provider``.

    ``raw_provider`` peut être :

    - une **string** (rétro-compat) : un seul provider déclaré.
    - une **liste de strings** : plusieurs providers candidats. L'apprenant
      doit choisir via ``DSOXLAB_PROVIDER``, ``dsoxlab use <name>`` (qui
      pose ``active_provider`` dans le contexte session), ou laisser
      résoudre tout seul si la liste a un seul item.

    Priorité de résolution (la première règle qui matche gagne) :

    1. ``DSOXLAB_PROVIDER`` env var (override one-shot, doit appartenir à la
       liste si une liste est déclarée).
    2. ``context_provider`` (lu depuis ``.dsoxlab-context.json``).
    3. La string brute si le YAML déclare une string, OU le seul item si
       le YAML déclare une liste à un élément.
    4. Sinon (plusieurs candidats, aucun choix actif) : le provider reste
       **non résolu** (``""``). Ce n'est pas une erreur : lister, valider
       ou noter des labs ne dépend d'aucun provider. Seules les commandes
       d'infrastructure l'exigent, via
       :meth:`InfraDefinition.require_provider`, qui lève alors une
       ``ValueError`` guidant vers ``dsoxlab use``.

    Returns:
        ``(provider_résolu_ou_chaîne_vide, providers_available)``. La liste
        retournée vaut ``[]`` quand le YAML déclare une string (pas de choix
        possible), sinon contient les candidats déclarés.
    """
    if isinstance(raw_provider, str):
        candidates: list[str] = []
        default_solo = raw_provider
    elif isinstance(raw_provider, list):
        candidates = [str(p).strip() for p in raw_provider if str(p).strip()]
        if not candidates:
            raise ContractError(
                meta_path, "infra.provider", "contract_provider_empty_list"
            )
        default_solo = candidates[0] if len(candidates) == 1 else ""
    else:
        raise ContractError(
            meta_path, "infra.provider", "contract_provider_bad_type",
            got=type(raw_provider).__name__,
        )

    env = os.environ.get("DSOXLAB_PROVIDER", "").strip()
    if env:
        if candidates and env not in candidates:
            raise ContractError(
                meta_path, "infra.provider", "contract_provider_not_declared",
                provider=env, candidates=", ".join(candidates),
            )
        return env, candidates

    if context_provider:
        if candidates and context_provider not in candidates:
            # Contexte stale : on le laisse passer mais on aurait pu
            # raise ; on préfère retomber sur la résolution par défaut.
            pass
        elif context_provider:
            return context_provider, candidates

    if default_solo:
        return default_solo, candidates

    # Plusieurs candidats, aucun choix actif : on ne lève pas ici. La
    # lecture du meta.yml sert aussi aux commandes qui n'ont que faire
    # d'un provider (list-labs, show, validate-structure, scores…) ;
    # les faire échouer sur une ambiguïté d'infra serait absurde.
    # L'exigence est portée par require_provider(), appelée uniquement
    # par les commandes d'infrastructure.
    return "", candidates


@dataclass
class HostDefinition:
    """Une VM déclarée dans ``meta.yml: infra.hosts``.

    L'IP n'est plus une donnée du contrat : elle est calculée par le
    provider (Terraform output ``hosts``) et exposée via l'inventory
    Ansible généré dynamiquement par dsoxlab. Le champ ``ip`` est
    conservé en mode rétro-compat pour les anciens ``meta.yml``.
    """

    name: str
    ip: str = ""  # legacy/optionnel, calculé dynamiquement par provider
    distro: str = ""
    role: str = ""
    ram_mb: int = 1024
    vcpu: int = 1
    disk_gb: int = 10
    extra_disk_gb: int = 0
    """Taille d'un 2e disque additionnel attaché à la VM (en GiB).
    0 = pas de disque additionnel (cas courant). Utile pour les labs
    RHCSA/LFCS qui exigent un vrai bloc device pour partitionner +
    LVM (ex. capstone RHCSA tâches 1-3). Le disque apparaît dans la
    VM comme ``/dev/vdb`` sur kvm/incus, ``/dev/xvdb`` sur outscale."""
    optional: bool = False
    """Vrai pour un hôte de ``meta.yml: infra.optional_hosts`` (0.9.0, issue
    #365). Un tel hôte n'est provisionné que pour les labs qui le citent (par
    ``targets[].host`` ou ``roles``), jamais par un ``provision`` du catalogue
    entier, et il ne compte pas dans la mémoire que le catalogue demande.

    Il vit pourtant dans la même liste que les autres, **après eux** : son
    adresse dérive de sa position, et le placer à la fin garantit que déclarer
    un hôte optionnel ne déplace aucune machine commune."""


@dataclass
class InfraDefinition:
    """Topologie d'infrastructure (provider + réseau + VMs).

    Le provider sélectionne le sous-dossier ``infra/terraform/<provider>/``
    consommé par ``dsoxlab provision``. Surchargeable au runtime via
    la variable d'env ``DSOXLAB_PROVIDER``.
    """

    provider: str = "kvm"
    """Provider d'infrastructure courant — ``kvm`` | ``outscale`` | ``aws``
    | ``gcp`` | ``azure`` | ``vagrant`` | ``incus``.

    Vaut ``""`` quand le ``meta.yml`` déclare plusieurs candidats et
    qu'aucun choix n'est actif : le provider est alors **non résolu**.
    Tout code d'infrastructure doit passer par :meth:`require_provider`
    plutôt que lire ce champ directement."""

    providers_available: list[str] = field(default_factory=list)
    """Liste des providers candidats déclarés dans ``meta.yml``. Vide si
    le repo ne déclare qu'un seul provider (rétro-compat) ; non-vide
    quand l'apprenant peut choisir entre plusieurs (ex. ``[kvm, outscale]``).
    Utile à la CLI pour proposer des choix valides à ``dsoxlab use``."""

    network: str = ""
    cidr: str = ""
    bootstrap: str = ""
    """Playbook du **socle du catalogue**, joué une fois après ``provision``.

    Chemin relatif à la racine du dépôt. Optionnel : la plupart des catalogues
    n'ont pas de base commune à poser, et ceux qui en ont une la payaient jusqu'ici
    dans chaque ``setup.yaml`` (issue #213).

    Le parseur ne vérifie pas que le fichier existe — ce n'est pas son rôle, et un
    catalogue doit continuer de charger. ``validate-structure`` le réclame, et
    ``provision`` refuse de conclure sans lui."""

    autostart: bool = False
    """Les machines démarrent-elles avec l'hôte ? **Non, sauf demande** (issue #377).

    Jusqu'à 0.9.4, les templates kvm et incus posaient le démarrage automatique
    sans condition : au redémarrage d'un poste de formation, toutes les VM de
    tous les catalogues remontaient seules, y compris celles qu'on avait
    arrêtées exprès (sept VM et 12 Go le 2026-11-16).

    Seul le booléen YAML ``true`` l'active. Toute autre valeur, la chaîne
    ``"true"`` comprise, le laisse coupé : se tromper dans ce sens coûte un
    ``virsh start``, se tromper dans l'autre tient des machines en mémoire.
    Le réseau libvirt, lui, garde son démarrage automatique : il ne coûte rien,
    et sans lui une VM relancée à la main refuse un réseau inactif."""

    hosts: list[HostDefinition] = field(default_factory=list)
    providers: dict[str, dict[str, Any]] = field(default_factory=dict)
    """Overrides spécifiques par provider — lus par le module Terraform
    correspondant. Exemple : ``providers.aws.region``,
    ``providers.kvm.libvirt_uri``."""

    @property
    def common_hosts(self) -> list[HostDefinition]:
        """Les hôtes du catalogue, ceux qu'un ``provision`` sans ``--host`` monte."""
        return [h for h in self.hosts if not h.optional]

    @property
    def optional_hosts(self) -> list[HostDefinition]:
        """Les hôtes optionnels, montés seulement pour les labs qui les citent."""
        return [h for h in self.hosts if h.optional]

    def host(self, name: str) -> HostDefinition | None:
        """Retourne la HostDefinition par son nom, ou None."""
        for h in self.hosts:
            if h.name == name:
                return h
        return None

    def require_provider(self) -> str:
        """Retourne le provider courant, ou lève si aucun n'est résolu.

        À appeler par tout code qui a réellement besoin d'un provider
        (Terraform, snapshots, inventory). Les commandes qui n'en ont pas
        besoin ne doivent jamais l'appeler : elles fonctionnent très bien
        avec un provider non résolu.

        Raises:
            ProviderUnresolved: si aucun provider n'est résolu. La CLI la
                catche et compose le message traduit qui guide vers
                ``dsoxlab use --provider <name>``.
        """
        if self.provider:
            return self.provider
        raise ProviderUnresolved(list(self.providers_available))

    def provider_config(self, provider: str | None = None) -> dict[str, Any]:
        """Retourne le dict d'overrides du provider courant ou nommé."""
        return dict(self.providers.get(provider or self.provider, {}))


@dataclass
class SectionDefinition:
    """Une section pédagogique du dépôt (ordre + groupement de labs)."""

    id: str
    title: str = ""
    description: str = ""
    labs: list[str] = field(default_factory=list)
    """Chemins relatifs depuis ``<repo>/labs/``."""


@dataclass
class SyncDefinition:
    """L'API de synchronisation que ce catalogue déclare, et son client OAuth.

    **Quatre adresses publiques, aucun secret.** Un client OAuth *public* avec
    PKCE n'en a pas besoin, et c'est pour cela que ce bloc peut vivre dans un
    dépôt versionné sans rien y exposer. Si un jour un champ ressemblant à un
    secret apparaît ici, c'est que la conception a dérivé.

    Le protocole est **nommé**, pas supposé : un catalogue dit à quel contrat il
    parle, et le moteur refuse ce qu'il ne sait pas parler plutôt que d'envoyer
    une charge qu'un autre portail ne relira pas.
    """

    protocol: str = ""
    """Le contrat de synchronisation. Seul ``learner-sync/1`` est implémenté.

    Une valeur inconnue fait refuser l'envoi en nommant ce qui est attendu : une
    charge émise au hasard serait acceptée par la passerelle puis illisible, et
    l'apprenant croirait avoir synchronisé."""

    api: str = ""
    """Racine de l'API, en ``https``. Les chemins sont ceux du protocole."""

    issuer: str = ""
    """L'``issuer`` OIDC. Il identifie le portail et **nomme la session** locale.

    Distinct de ``oauth_domain`` : chez Cognito, un domaine personnalisé sert
    les points d'entrée OAuth alors que l'émetteur reste l'URL du pool. Les
    confondre mène à un 404 sur l'autorisation, mesuré."""

    oauth_domain: str = ""
    """Racine des points d'entrée OAuth (``/oauth2/authorize``, ``/oauth2/token``)."""

    client_id: str = ""
    """Identifiant du client OAuth **public** dédié à la CLI.

    Pas celui du site : un client web n'autorise que son propre retour. Il en
    faut un second, déclarant l'adresse que l'un des deux champs ci-dessous
    nomme."""

    callback_url: str = ""
    """Adresse ``https`` où l'autorisation revient, quand il n'y a pas de boucle.

    Le fournisseur y renvoie l'apprenant avec le code dans l'URL ; une page
    l'affiche, et l'apprenant le recopie dans la CLI. Plus lent qu'une boucle
    locale, mais **parfois le seul chemin** : la page de connexion gérée de
    Cognito, version 2, refuse de servir une autorisation dont le retour est en
    ``http``, y compris vers la boucle locale, et répond 403. Mesuré sur un pool
    réel : même client, retour en ``https`` 302, retour en
    ``http://127.0.0.1:…`` 403. Enregistrer l'adresse ne suffit donc pas, et
    l'API, elle, l'accepte sans broncher.

    Exclusif de ``callback_port`` : déclarer les deux ne dit pas lequel sert."""

    callback_port: int = 0
    """Port de la boucle locale où revient l'autorisation.

    **Fixe, et non éphémère** : le fournisseur compare les URL de retour à
    l'identique, port compris. Il doit figurer tel quel dans la configuration du
    client. ``0`` veut dire « non déclaré »."""


@dataclass
class ProtectedDefinition:
    """``learning.protected`` : les épreuves sont notées par le serveur (ADR-0015, POC).

    Déclaré pour tout le catalogue. Le serveur est celui du portail ``sync`` :
    aucune autre adresse, donc aucun autre hôte à qui présenter le jeton.
    """

    protocol: str = ""


def _coercer_protege(learning_data: dict[str, Any], meta_path: Path) -> ProtectedDefinition | None:
    """``learning.protected``, ou ``None`` s'il n'est pas déclaré."""
    if learning_data.get("protected") is None:
        return None
    protected_data = as_mapping(learning_data.get("protected"), "learning.protected", meta_path)
    return ProtectedDefinition(protocol=str(protected_data.get("protocol") or ""))


@dataclass
class LearningDefinition:
    """Où ce catalogue attend qu'on remette une preuve d'apprentissage.

    Un bloc racine plutôt qu'un champ de plus sous ``repo:`` : la remise n'est
    pas l'identité du dépôt, et ce qui viendra ensuite (une page de reprise, un
    format attendu) tiendra ici sans étaler ``repo.*``.

    **Ce que ``portal_url`` ne dit pas.** Elle ne dit pas que le portail est
    joignable depuis la machine où l'outil tourne, ni que le navigateur y tourne
    aussi. Un apprenant dans WSL, dans une VM ou derrière SSH lit un lien et
    décide. Elle ne dit pas non plus que ce portail est approuvé par qui que ce
    soit : il est **déclaré par ce catalogue**, et c'est ainsi que la CLI le
    présente.

    **Et elle ne déclenche aucun envoi.** C'est ``sync`` qui en rend un
    possible, et lui seul : cette docstring affirmait « il n'envoie rien,
    jamais », ce qui était vrai du seul lien de remise et l'est resté. Un envoi
    demande désormais trois coïncidences, et il en manque toujours deux par
    défaut : un bloc ``sync`` déclaré, un ``dsoxlab login`` joué, un
    ``dsoxlab push`` tapé.

    Ce qui n'a pas changé, et qui comptait : **pas de jeton, pas de clé d'API,
    pas d'en-tête d'autorisation, pas de webhook, pas de commande.** Un dépôt
    versionné n'est pas un endroit où poser un secret, et un catalogue ne donne
    pas d'ordres au moteur. ``sync`` ne déclare que des adresses publiques et un
    identifiant de client **public**, celui que PKCE permet d'employer sans
    secret.
    """

    portal_url: str = ""
    """URL de remise, en ``https`` — voir :func:`dsoxlab.security.urls.url_de_portail`.

    Vide veut dire « aucun portail », et c'est le cas par défaut : dsoxlab
    n'affiche alors aucun lien et n'invente aucune adresse."""

    protected: ProtectedDefinition | None = None
    """``None`` par défaut : les labs sont validés en local, comme toujours."""

    sync: SyncDefinition | None = None
    """Comment remettre les preuves **sans** passer par le navigateur.

    ``None`` est le défaut et le reste pour tout catalogue qui ne l'écrit pas :
    ``dsoxlab login`` et ``dsoxlab push`` répondent alors que ce catalogue ne
    déclare aucune synchronisation, et rien ne quitte la machine."""


def _coercer_sync(
    learning_data: Mapping[str, Any], meta_path: Path
) -> SyncDefinition | None:
    """``learning.sync``, ou ``None`` quand le catalogue n'en déclare pas.

    ``None`` plutôt qu'un objet aux champs vides : « ce catalogue ne
    synchronise pas » et « il le déclare à moitié » appellent deux messages, et
    un objet vide les confondrait. Aucune validation ici — le parseur du
    contrat v1 charge, il ne refuse pas un catalogue ; la politique s'applique
    au point d'usage, dans ``services/sync_service.configuration``.
    """
    sync_data = as_mapping(learning_data.get("sync"), "learning.sync", meta_path)
    if not sync_data:
        return None
    return SyncDefinition(
        protocol=str(sync_data.get("protocol") or ""),
        api=str(sync_data.get("api") or ""),
        issuer=str(sync_data.get("issuer") or ""),
        oauth_domain=str(sync_data.get("oauth_domain") or ""),
        client_id=str(sync_data.get("client_id") or ""),
        callback_url=str(sync_data.get("callback_url") or ""),
        callback_port=as_int(
            sync_data.get("callback_port"), 0, "learning.sync.callback_port", meta_path
        ),
    )


def _coercer_solutions(valeur: object) -> str:
    """`repo.solutions`, ramené aux deux seules valeurs que le contrôle lit.

    Une valeur inconnue vaut ``encrypted`` : un contrôle ne se relâche pas sur
    une faute de frappe. `plaintext` est donc le seul mot qui le désarme, et il
    faut l'écrire exactement.
    """
    return "plaintext" if str(valeur or "").strip() == "plaintext" else "encrypted"


def _coercer_learning(learning_data: dict[str, Any], meta_path: Path) -> LearningDefinition:
    return LearningDefinition(
        portal_url=str(learning_data.get("portal_url") or ""),
        sync=_coercer_sync(learning_data, meta_path),
        protected=_coercer_protege(learning_data, meta_path),
    )


@dataclass
class RepoMetadata:
    """Contrat déclaratif du dépôt fournisseur (`meta.yml` racine).

    Cette dataclass est le pivot du framework : elle déclare l'identité du
    dépôt, son infrastructure (si KVM/incus) et l'ordre pédagogique des
    labs. Tout autre code de dsoxlab consomme cette structure pour rester
    domain-agnostic.
    """

    id: str
    """Slug unique du dépôt — ex. ``linux-training``."""

    category: str = ""
    """Catégorie technique — ex. ``linux``, ``ansible``, ``kubernetes``.

    Optionnelle depuis 0.1.88 : elle ne sert qu'à donner sa ``section`` par
    défaut à un lab, et un dépôt qui ne provisionne que de l'infra n'en a aucun.
    ``validate-structure`` la réclame dès que des labs existent."""

    title: str = ""
    blog_url: str = ""
    description: str = ""
    issues_url: str = ""

    solutions: str = "encrypted"
    """Comment ce dépôt tient ses solutions de référence : ``encrypted`` ou
    ``plaintext``.

    Le défaut est ``encrypted``, parce qu'une solution livrée en clair gâche le
    lab et que git la garde pour toujours. Mais deux catalogues de la
    collection enchaînent leurs labs, le point de départ de l'un étant la
    solution du précédent : le fichier doit alors pouvoir être copié comme
    fixture, et le clair est un choix de conception, pas un oubli. Ils le
    déclarent, et le contrôle ne les accuse plus.

    Une valeur inconnue vaut ``encrypted`` : on ne relâche pas un contrôle sur
    une faute de frappe."""
    """Où déposer une issue qui concerne **ce catalogue**, et non le moteur.

    Optionnel. Absent, ``dsoxlab support --issue`` retombe sur le remote ``origin``
    du dépôt, ce qui suppose un hébergeur dont les issues vivent sous
    ``<dépôt>/issues``. Le déclarer lève cette supposition."""

    infra: InfraDefinition = field(default_factory=InfraDefinition)
    learning: LearningDefinition = field(default_factory=LearningDefinition)
    """Où remettre une preuve d'apprentissage, si ce catalogue le déclare."""

    sections: list[SectionDefinition] = field(default_factory=list)
    path: Path = field(default_factory=Path)
    """Répertoire racine du dépôt (parent du meta.yml)."""

    schema_version: int = DEFAULT_SCHEMA_VERSION
    """Version du contrat d'entrée que ce ``meta.yml`` déclare respecter.

    Absente du fichier = 1, la seule valeur possible aujourd'hui. Voir
    :mod:`dsoxlab.models.schema_version`."""

    @classmethod
    def from_yaml(
        cls,
        meta_path: Path,
        *,
        context_provider: str | None = None,
        lang: str = "en",
    ) -> RepoMetadata:
        """Charge RepoMetadata depuis un fichier meta.yml.

        Args:
            meta_path: chemin du ``meta.yml`` à lire.
            context_provider: provider actif lu depuis le contexte
                session (``.dsoxlab-context.json: active_provider``).
                Utilisé en fallback si ``meta.yml`` déclare plusieurs
                providers candidats et que ``DSOXLAB_PROVIDER`` n'est
                pas posé.
            lang: langue préférée. Si elle n'est pas ``en`` et qu'un
                ``meta.<lang>.yml`` existe à côté, ses titres et
                descriptions surchargent ceux du ``meta.yml``.

        Lève :class:`~dsoxlab.models._contract.ContractError` si
        ``repo.id``/``repo.category`` manquent, ou si un champ du ``meta.yml``
        n'a pas le type que le contrat attend. C'est un ``ValueError``, et il
        porte une clé i18n : ce fichier-ci s'affiche, donc la CLI compose la
        phrase dans la langue de l'apprenant.

        Une résolution de provider ambiguë (plusieurs candidats, aucun
        choix actif) **ne lève pas** : ``infra.provider`` reste vide et
        l'erreur est différée à ``infra.require_provider()``, appelée par
        les seules commandes d'infrastructure.
        """
        with meta_path.open(encoding="utf-8") as fh:
            data = yaml.safe_load(fh) or {}

        # `or {}` couvre le fichier vide, pas une racine en liste ou en scalaire
        # (ni un bloc `repo:` qui ne serait pas un mapping) : l'accès `.get`
        # lèverait alors AttributeError au lieu du ValueError attendu par la CLI.
        if not isinstance(data, dict):
            raise ContractError(
                meta_path, "meta.yml", "contract_root_not_mapping",
                got=type(data).__name__,
            )

        # AVANT `repo.id` : un meta.yml v2 pourrait très bien ne plus déclarer
        # ce bloc. Réclamer d'abord un champ dont on ignore s'il existe encore
        # dans cette version enverrait l'auteur sur une fausse piste.
        schema_version = read_schema_version(data, meta_path)

        # Après la version, avant toute lecture de champ : la traduction ne
        # décide de rien, elle ne fait que remplacer des libellés déjà
        # structurés par le fichier de base.
        _apply_translation(data, meta_path, lang)

        repo = data.get("repo") or {}
        if not isinstance(repo, dict):
            raise ContractError(
                meta_path, "repo", "contract_field_not_mapping",
                got=type(repo).__name__,
            )
        # `category` n'est plus exigé ici (issue #231). Il est purement
        # pédagogique : il ne sert qu'à donner sa `section` par défaut à un lab.
        # Un dépôt qui ne provisionne que de l'infra, sans un seul `lab.yaml`,
        # devait jusqu'ici inventer une valeur que rien ne lisait. Le contrôle
        # n'a pas disparu, il a rejoint `validate-structure`, qui sait, lui, si
        # ce dépôt porte des labs.
        if not repo.get("id"):
            raise ContractError(meta_path, "repo", "contract_repo_required")

        infra_data = as_mapping(data.get("infra"), "infra", meta_path)
        hosts_data = as_mapping_list(infra_data.get("hosts"), "infra.hosts", meta_path)
        optional_data = as_mapping_list(
            infra_data.get("optional_hosts"), "infra.optional_hosts", meta_path
        )
        # Provider courant : env > contexte session > meta.yml (string OU
        # liste à 1 élément) > non résolu ("") si liste à plusieurs sans
        # choix — voir InfraDefinition.require_provider().
        provider, providers_available = _provider_du_catalogue(
            infra_data, context_provider=context_provider, meta_path=meta_path,
        )

        infra = InfraDefinition(
            provider=provider,
            providers_available=providers_available,
            network=infra_data.get("network", ""),
            cidr=infra_data.get("cidr", ""),
            bootstrap=str(infra_data.get("bootstrap") or ""),
            autostart=infra_data.get("autostart") is True,
            # Les hôtes optionnels APRÈS les communs : l'adresse d'un hôte dérive
            # de sa position, et cet ordre garantit qu'en déclarer un ne déplace
            # aucune machine commune (issue #365).
            hosts=[
                _host_definition(h, "infra.hosts", meta_path)
                for h in hosts_data
            ] + [
                _host_definition(h, "infra.optional_hosts", meta_path, optional=True)
                for h in optional_data
            ],
            providers=_provider_overrides(infra_data.get("providers"), meta_path),
        )

        # `learning` est lu comme `infra` : un mapping tolérant, jamais exigé.
        # L'URL n'est PAS validée ici — le parseur du contrat v1 ne refuse pas un
        # catalogue, il le charge. La politique s'applique au point d'usage, et
        # `validate-structure` la dit à l'auteur.
        learning_data = as_mapping(data.get("learning"), "learning", meta_path)
        learning = _coercer_learning(learning_data, meta_path)

        sections = [
            SectionDefinition(
                id=str(s["id"]),
                title=s.get("title", ""),
                description=s.get("description", ""),
                labs=as_str_list(s.get("labs"), "sections[].labs", meta_path),
            )
            for s in as_mapping_list(data.get("sections"), "sections", meta_path)
        ]

        return cls(
            schema_version=schema_version,
            id=str(repo["id"]),
            category=str(repo.get("category") or ""),
            title=str(repo.get("title", "")),
            blog_url=str(repo.get("blog_url", "")),
            description=str(repo.get("description", "")),
            issues_url=str(repo.get("issues_url") or ""),
            solutions=_coercer_solutions(repo.get("solutions")),
            infra=infra,
            learning=learning,
            sections=sections,
            path=meta_path.parent.resolve(),
        )

    def lab_order(self) -> dict[str, int]:
        """Retourne un mapping ``<chemin-relatif>`` → index global pour le
        tri.

        L'index est croissant selon l'ordre des sections puis l'ordre des
        labs dans chaque section.
        """
        order: dict[str, int] = {}
        idx = 0
        for section in self.sections:
            for lab_path in section.labs:
                order[lab_path] = idx
                idx += 1
        return order
