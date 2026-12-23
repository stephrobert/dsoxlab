"""Routeur Terraform multi-provider.

dsoxlab orchestre Terraform via la CLI ``terraform`` (pas de lib Python
officielle disponible). Le code de provisioning vit **dans le package
dsoxlab** (``dsoxlab/templates/terraform/<provider>/``), pas dans les
dépôts fournisseurs — qui ne contiennent que du déclaratif (meta.yml +
labs).

Cycle d'exécution ``dsoxlab provision`` :

1. Lit ``meta.yml: infra.provider`` du dépôt fournisseur courant.
2. Copie ``templates/terraform/<provider>/*.tf`` vers le **work-dir
   XDG** : ``~/.local/state/dsoxlab/<repo-id>/terraform/<provider>/``.
3. Génère ``<work-dir>/.dsoxlab.auto.tfvars.json`` depuis
   ``meta.yml: infra.hosts[]`` + ``providers.<provider>``.
4. Lance ``terraform -chdir=<work-dir> {init,apply,destroy,output}``.

Le state ``terraform.tfstate``, le dossier ``.terraform/`` et le tfvars
généré vivent dans le work-dir XDG — jamais dans le dépôt training.
Plusieurs apprenants peuvent travailler sur le même repo training en
parallèle, chacun avec son state local isolé.

Contrat invariant des providers (templates/terraform/README.md) :

- Outputs ``hosts`` (map FQDN → IP) et ``bastion`` (objet ou null).
- VMs cloud en réseau privé + bastion public obligatoire (cf.
  REFACTORING-PLAN §11.8).
"""

from __future__ import annotations

import hashlib
import ipaddress
import json
import logging
import os
import re
import shutil
import signal
import subprocess
from collections.abc import Callable, Iterable
from contextlib import suppress
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..config import xdg_state_home
from ..i18n import _
from ..interrupt import EVENT_INTERRUPT, Interrupted, Stage, interruptible
from ..models.repo import HostDefinition, ProviderUnresolved, RepoMetadata
from ..templates import terraform_template
from ..utils.shell import CommandError, run_command
from . import credentials as creds_mod
from . import libvirt

logger = logging.getLogger(__name__)

#: Les types de ressource Terraform qui **sont** une machine, par provider
#: packagé. Seuls comptent ici les providers dont l'hyperviseur est
#: interrogeable (cf. ``infra.libvirt.INSPECTABLE_PROVIDERS``) : ailleurs, la
#: comparaison state/hyperviseur n'a pas de second terme.
_DOMAIN_RESOURCE_TYPES = frozenset({"libvirt_domain"})


class TerraformNotInstalled(RuntimeError):
    """Levée si la CLI ``terraform`` n'est pas dans le PATH."""


class ProviderNotImplemented(RuntimeError):
    """Levée si le provider sélectionné n'a pas de template packagé
    dans ``dsoxlab/templates/terraform/<provider>/``.
    """


class EfiLoaderUnavailable(RuntimeError):
    """Levée quand libvirt n'expose aucun firmware EFI utilisable.

    Le template désigne son loader au lieu de laisser libvirt le choisir (issue
    #234) : sans chemin, le plan n'a rien à poser. Mieux vaut s'arrêter ici, où
    la cause est connue, que laisser Terraform échouer sur une variable absente.
    """


@dataclass
class ProvisionResult:
    """Résultat d'un ``terraform apply``."""

    outputs: dict[str, dict[str, Any]]
    """Outputs JSON natifs (sortie de ``terraform output -json``).

    Format Terraform : ``{"<output_name>": {"sensitive": bool,
    "type": ..., "value": ...}}``.
    """

    hosts: dict[str, str]
    """Map FQDN → IP extraite de l'output ``hosts``."""

    warnings: list[str] = field(default_factory=list)
    """Messages déjà traduits que l'appelant doit **afficher**.

    Un bail DHCP refusé n'empêche pas l'apply, mais condamne l'hôte à un
    « injoignable » ultérieur sans cause visible : le dire seulement au
    journal, c'est ne le dire à personne."""


def is_available() -> bool:
    """Retourne True si la CLI ``terraform`` est dans le PATH et répond.

    ``run_command(check=False)`` ne lève plus quand le binaire manque (0.1.77) :
    il rend un résultat en échec. Attendre une exception rendait donc toujours
    vrai, et ``instructor bootstrap`` affichait « terraform : OK » sans
    Terraform (issue #522).
    """
    try:
        return run_command(["terraform", "version"], check=False).ok
    except (CommandError, FileNotFoundError):
        return False


def _xdg_state_home() -> Path:
    """Alias historique : la définition vit désormais dans ``config``.

    Deux copies du même chemin finissent par diverger, et un ``XDG_STATE_HOME``
    personnalisé n'en aurait déplacé qu'une.
    """
    return xdg_state_home()


def workdir(repo_meta: RepoMetadata) -> Path:
    """Retourne le work-dir XDG du provider courant pour ce dépôt.

    Arborescence du work-dir :

        ~/.local/state/dsoxlab/<repo-id>/
        ├── cloud-init/                    ← templates partagés
        │   ├── almalinux.yaml.tmpl
        │   └── ubuntu.yaml.tmpl
        └── terraform/<provider>/
            ├── main.tf, variables.tf, …    ← copiés depuis le package
            ├── .dsoxlab.auto.tfvars.json   ← généré par write_tfvars()
            └── terraform.tfstate            ← state local

    Le path relatif ``${path.module}/../../cloud-init/<distro>.yaml.tmpl``
    dans les templates Terraform pointe ainsi vers les bons fichiers
    cloud-init.

    Raises:
        ProviderNotImplemented: si aucun template n'est packagé pour
            ce provider dans dsoxlab/templates/terraform/<provider>/.
    """
    provider = repo_meta.infra.require_provider()
    try:
        template_dir = terraform_template(provider)
    except FileNotFoundError as exc:
        raise ProviderNotImplemented(str(exc)) from exc

    repo_root = _xdg_state_home() / "dsoxlab" / repo_meta.id
    work = repo_root / "terraform" / provider
    work.mkdir(parents=True, exist_ok=True)

    # Synchronise les fichiers .tf et tout asset auxiliaire (sauf state).
    for src in template_dir.iterdir():
        if src.is_file():
            dst = work / src.name
            if not dst.exists() or src.read_bytes() != dst.read_bytes():
                shutil.copy2(src, dst)

    # Synchronise aussi les templates cloud-init partagés vers
    # <repo-root>/cloud-init/ (path relatif ../../cloud-init/ depuis
    # le terraform module).
    from ..templates import template_root

    cloud_init_src = template_root() / "cloud-init"
    cloud_init_dst = repo_root / "cloud-init"
    cloud_init_dst.mkdir(parents=True, exist_ok=True)
    for src in cloud_init_src.iterdir():
        if src.is_file():
            dst = cloud_init_dst / src.name
            if not dst.exists() or src.read_bytes() != dst.read_bytes():
                shutil.copy2(src, dst)

    return work


# Alias rétro-compat — déprécié, à supprimer
#: Les ressources qui portent UNE machine, indexées par son FQDN (la clé du
#: ``for_each`` des trois templates). Lire la clé plutôt que l'attribut
#: ``name`` : incus remplace les points du FQDN par des tirets dans le nom.
_HOST_RESOURCE_TYPES = frozenset({"libvirt_domain", "incus_instance", "outscale_vm"})


def hotes_au_state(repo_meta: RepoMetadata) -> set[str] | None:
    """Les FQDN dont le state du provider courant porte la machine.

    Un state **absent** rend un ensemble vide : c'est un fait, rien n'existe.
    Un state **illisible** rend ``None`` : on n'a pas pu savoir, et l'appelant
    doit choisir le repli le moins destructeur.
    """
    provider = repo_meta.infra.provider
    if not provider:
        return set()
    state_file = (
        _xdg_state_home() / "dsoxlab" / repo_meta.id / "terraform" / provider
        / "terraform.tfstate"
    )
    if not state_file.is_file():
        return set()
    try:
        data = json.loads(state_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        logger.warning("tfstate unreadable (%s): %s", state_file, exc)
        return None
    return _cles_des_machines(data) if isinstance(data, dict) else None


def hotes_hors_contrat(repo_meta: RepoMetadata) -> list[str]:
    """Les machines du state que ce ``meta.yml`` ne déclare pas (issue #357).

    Ni communes ni optionnelles : un ``apply`` sans ``-target`` les sortirait
    du ``for_each`` et Terraform les **détruirait**. C'est le cas de deux
    checkouts d'un même dépôt (deux clones, deux worktrees) qui partagent le
    state, nommé par ``repo.id`` et non par chemin, et dont l'un déclare un
    hôte que l'autre ignore.

    Un state illisible rend une liste vide : Terraform échouera de lui-même
    sur ce même fichier, avant de planifier quoi que ce soit. Voir
    docs/decisions/0013-refuse-out-of-contract-hosts.md
    """
    presents = hotes_au_state(repo_meta)
    if not presents:
        return []
    declares = {h.name for h in repo_meta.infra.hosts}
    return sorted(presents - declares)


def _est_une_machine(res: object) -> bool:
    """Une ressource ``host`` gérée, de l'un des types qui portent une machine."""
    return (
        isinstance(res, dict)
        and res.get("mode", "managed") == "managed"
        and res.get("type") in _HOST_RESOURCE_TYPES
        and res.get("name") == "host"
    )


def _cles_des_machines(data: dict[str, Any]) -> set[str]:
    """Les clés ``for_each`` (les FQDN) des machines d'un state déjà lu."""
    cles = (
        inst.get("index_key")
        for res in data.get("resources", []) if _est_une_machine(res)
        for inst in res.get("instances", []) if isinstance(inst, dict)
    )
    return {cle for cle in cles if isinstance(cle, str) and cle}


def hotes_actifs(
    repo_meta: RepoMetadata,
    *,
    demandes: Iterable[str] | None = None,
    retires: Iterable[str] = (),
    existants_seulement: bool = False,
) -> list[tuple[int, HostDefinition]]:
    """Les hôtes que Terraform doit connaître, chacun avec son index stable.

    Tous les hôtes communs, plus les hôtes optionnels (issue #365) qui sont :

    - ``demandes`` par cet appel (un lab qui les cite, un ``--host``) ;
    - ou **déjà au state** : un ``provision`` du catalogue ne doit pas
      détruire les machines qu'un lab a montées, et c'est ce qu'il ferait en
      les retirant de ``var.hosts``.

    ... sauf ceux qui sont ``retires``, et c'est ainsi qu'ils se détruisent :
    sortis du ``for_each``, seules leurs instances partent (jamais de
    ``destroy -target``, qui emporte les autres machines).

    Un state illisible fait retenir tous les hôtes optionnels : au pire on en
    crée un de trop, alors que les écarter en détruirait.

    ``existants_seulement`` écarte aussi les hôtes COMMUNS absents du state. Il
    sert au retrait des hôtes optionnels, qui joue un ``apply`` sans cible :
    après un ``start`` qui n'a monté que les hôtes d'un lab, cet ``apply``
    créait les hôtes communs jamais provisionnés (vu sur le catalogue
    kubernetes, trois machines et 10 Go de RAM). Un state illisible garde
    l'ancien comportement : on ne sait pas ce qui existe.

    L'index est la position dans la liste COMPLÈTE du ``meta.yml``, jamais dans
    la liste rendue, pour qu'aucune adresse ne bouge d'un provisionnement au
    suivant. Voir docs/decisions/0012-optional-hosts-stable-index.md
    """
    voulus = set(demandes or ())
    sortis = set(retires)
    besoin_du_state = repo_meta.infra.optional_hosts or existants_seulement
    presents = hotes_au_state(repo_meta) if besoin_du_state else set()
    actifs: list[tuple[int, HostDefinition]] = []
    for index, h in enumerate(repo_meta.infra.hosts):
        if (existants_seulement and not h.optional and presents is not None
                and h.name not in presents):
            continue
        if h.optional:
            if h.name in sortis:
                continue
            if presents is not None and h.name not in voulus and h.name not in presents:
                continue
        actifs.append((index, h))
    return actifs


def provider_dir(repo_meta: RepoMetadata) -> Path:
    """DEPRECATED : utilise ``workdir(repo_meta)`` à la place."""
    return workdir(repo_meta)


def _hotes_pour_terraform(actifs: list[tuple[int, HostDefinition]]) -> list[dict[str, Any]]:
    """La variable ``hosts`` des templates, avec l'index stable de chaque hôte."""
    return [
        {
            "name": h.name, "distro": h.distro, "role": h.role,
            "ram_mb": h.ram_mb, "vcpu": h.vcpu, "disk_gb": h.disk_gb,
            "extra_disk_gb": h.extra_disk_gb, "index": index,
        }
        for index, h in actifs
    ]


def _variables_du_provider(repo_meta: RepoMetadata) -> dict[str, Any]:
    """Les variables qu'un seul provider déclare.

    Chacune n'est passée qu'au provider qui la déclare : la passer aux autres
    ferait échouer leur plan sur une variable inconnue.
    """
    provider = repo_meta.infra.provider
    variables: dict[str, Any] = {}
    # Le firmware EFI n'est pas écrit dans le template : il est demandé à la
    # machine (issue #234). Seul kvm en a besoin.
    #
    # write_tfvars ÉCRIT UN FICHIER : elle ne lève pas parce qu'une sonde
    # système n'a rien rendu. La faire dépendre de libvirt la rendait
    # inappelable sans hyperviseur, ce qui a cassé les contrôles de
    # documentation, qui l'invoquent pour chaque provider afin de relever les
    # chemins. La chaîne vide est écrite, et c'est `apply()` qui refuse de
    # partir — au moment où l'absence de firmware compte vraiment.
    if provider == "kvm":
        variables["efi_loader"] = libvirt.efi_loader() or ""
    # Le démarrage des machines avec l'hôte, sur demande seulement (issue #377).
    # outscale ne le déclare pas : une machine cloud n'a pas d'hôte qu'on
    # redémarre.
    if provider in ("kvm", "incus"):
        variables["autostart"] = repo_meta.infra.autostart
    return variables


def _provider_config_enrichi(repo_meta: RepoMetadata) -> dict[str, Any]:
    """Le ``provider_config`` du meta.yml, complété de la clé SSH et de la région."""
    # Charge la clé SSH publique du repo training pour la propager aux
    # templates cloud-init via provider_config.ssh_pubkey.
    pub_key = repo_meta.path / "ssh" / "id_ed25519.pub"
    provider_cfg = dict(repo_meta.infra.provider_config())
    if pub_key.is_file():
        provider_cfg.setdefault(
            "ssh_pubkey", pub_key.read_text(encoding="utf-8").strip()
        )

    # Enrichit provider_config avec la région du profil cloud (cas
    # outscale/aws/gcp/azure). Pour kvm/vagrant, region reste vide.
    profile_name = provider_cfg.get("profile") or None
    try:
        env_creds = creds_mod.load(repo_meta.infra.provider, profile_name)
    except (creds_mod.CredentialsNotFound, NotImplementedError):
        env_creds = {}
    region_from_profile = (
        env_creds.get("OSC_REGION")
        or env_creds.get("AWS_REGION")
        or env_creds.get("AWS_DEFAULT_REGION")
        or ""
    )
    if region_from_profile:
        provider_cfg.setdefault("region", region_from_profile)
    return provider_cfg


def write_tfvars(
    repo_meta: RepoMetadata, *,
    demandes: Iterable[str] | None = None, retires: Iterable[str] = (),
    existants_seulement: bool = False,
) -> Path:
    """Génère ``<work-dir>/.dsoxlab.auto.tfvars.json``.

    Variables exposées à Terraform :

    - ``network_name``   : nom du réseau (libvirt, VPC, Net Outscale...)
    - ``network_cidr``   : CIDR
    - ``hosts``          : les VMs que dit :func:`hotes_actifs`, avec leur index.
    - ``provider_config``: dict d'overrides du provider, enrichi
      automatiquement avec :
      - ``ssh_pubkey`` (lue depuis ``<repo>/ssh/id_ed25519.pub``)
      - ``region`` (lue depuis le profil cloud du provider —
        ``~/.osc/config.json`` pour outscale, ``~/.aws/config`` pour
        aws, etc.) si non déjà déclarée dans meta.yml
    """
    work = workdir(repo_meta)
    tfvars_path = work / ".dsoxlab.auto.tfvars.json"
    actifs = hotes_actifs(
        repo_meta, demandes=demandes, retires=retires,
        existants_seulement=existants_seulement,
    )

    provider_cfg = _provider_config_enrichi(repo_meta)

    # Le CIDR du Net peut etre surcharge par provider — utile quand un
    # provider exige une plage plus large (Outscale: /22 pour 2 subnets
    # /24 dans son Net) que celle utilisee par defaut en KVM (/24).
    network_cidr = (
        provider_cfg.get("cidr") or repo_meta.infra.cidr
    )

    payload = {
        # Identifiant du dépôt de labs : sert à nommer les ressources qui vivent
        # dans un espace partagé entre dépôts (le pool libvirt, par exemple).
        # Sans lui, deux dépôts utilisant la même distro se disputent le volume
        # de base, alors que chacun a son propre state Terraform et ignore
        # l'autre.
        "repo_id": repo_meta.id,
        "network_name": repo_meta.infra.network,
        "network_cidr": network_cidr,
        "hosts": _hotes_pour_terraform(actifs),
        "provider_config": provider_cfg,
        **_variables_du_provider(repo_meta),
    }

    # D'OÙ VIENT CHAQUE MACHINE, écrit sur la machine (issue #345). Rien n'est
    # ajouté pour un provider qui ne déclare pas ces variables, pour la raison
    # d'`efi_loader` ci-dessus ; `services.provenance` dit le reste.
    from ..services.provenance import tfvars_de_provenance

    payload.update(tfvars_de_provenance(
        repo_meta, provider=repo_meta.infra.provider,
        ressources=[h.name for _, h in actifs],
    ))

    tfvars_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return tfvars_path


def _provider_env(repo_meta: RepoMetadata) -> dict[str, str]:
    """Construit l'environnement à passer aux invocations terraform.

    Charge les credentials du provider courant via
    ``infra/credentials.py`` et les superpose à ``os.environ`` (sans
    écraser les variables explicitement posées par l'utilisateur).
    """
    profile_name = repo_meta.infra.provider_config().get("profile") or None
    try:
        creds = creds_mod.load(repo_meta.infra.provider, profile_name)
    except (creds_mod.CredentialsNotFound, NotImplementedError) as exc:
        # Pour kvm/vagrant : pas de creds, c'est normal.
        # Pour outscale/aws : remonter l'erreur si on tente provision.
        if isinstance(exc, NotImplementedError):
            return dict(os.environ)
        # CredentialsNotFound : message explicite mais on laisse remonter
        raise

    env = dict(os.environ)
    for key, value in creds.items():
        # On n'écrase pas si l'utilisateur a explicitement exporté.
        env.setdefault(key, value)
    return env


def init(
    repo_meta: RepoMetadata,
    *,
    on_event: Callable[[dict[str, Any]], None] | None = None,
) -> None:
    """Lance ``terraform init`` dans le dossier provider courant.

    Idempotent (Terraform skippe l'init si .terraform/ est à jour).
    Si ``on_event`` est fourni, utilise ``-json`` pour streamer les
    événements (téléchargement provider, etc.).
    """
    tf_dir = workdir(repo_meta)
    if not is_available():
        raise TerraformNotInstalled(_("err_terraform_missing"))

    cmd = ["terraform", f"-chdir={tf_dir}", "init", "-input=false"]
    if on_event is not None:
        cmd.append("-json")
        _stream_terraform(
            cmd, env=_provider_env(repo_meta), on_event=on_event,
            stage=Stage.TERRAFORM_INIT,
        )
    else:
        with interruptible(Stage.TERRAFORM_INIT):
            run_command(cmd, timeout=600, env=_provider_env(repo_meta))


def _state_has_resources(state_file: Path) -> bool:
    """True si le tfstate existe et contient au moins une ressource.

    Après un ``terraform destroy``, ``resources`` devient ``[]`` → False.
    """
    if not state_file.is_file():
        return False
    try:
        data = json.loads(state_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    return bool(data.get("resources"))


def _domains_in_state(state_file: Path) -> set[str] | None:
    """Les noms de machines que le state Terraform déclare connaître.

    Returns:
        L'ensemble des ``name`` des ressources domaine du state. Un state
        **absent** rend un ensemble **vide** : c'est un fait, il ne connaît rien.
        Un state présent mais **illisible** rend ``None``, qui veut dire « je
        n'ai pas pu savoir ». Confondre les deux ferait passer toutes les
        machines d'une infrastructure saine pour des restes, sur un simple
        fichier tronqué.
    """
    if not state_file.is_file():
        return set()
    try:
        data = json.loads(state_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        logger.warning("tfstate unreadable (%s): %s", state_file, exc)
        return None
    if not isinstance(data, dict):
        return None
    noms: set[str] = set()
    for res in data.get("resources", []):
        if not isinstance(res, dict) or res.get("type") not in _DOMAIN_RESOURCE_TYPES:
            continue
        for inst in res.get("instances", []):
            if not isinstance(inst, dict):
                continue
            attrs = inst.get("attributes")
            nom = attrs.get("name") if isinstance(attrs, dict) else None
            if isinstance(nom, str) and nom:
                noms.add(nom)
    return noms


@dataclass(frozen=True)
class OrphanScan:
    """Le résultat d'une recherche de machines restées sur l'hyperviseur.

    Trois situations, que l'appelant doit traiter différemment :

    - ``inspected`` vrai : l'hyperviseur a répondu, ``orphans`` fait foi (vide
      inclus, qui veut alors dire « rien ne traîne »).
    - ``inspected`` faux avec ``reason`` : on n'a **pas pu** regarder. Ne rien
      dire ferait passer une ignorance pour une garantie.
    - ``inspected`` faux sans ``reason`` : ce provider n'a pas d'état
      interrogeable ici, et n'en a jamais eu. Rien à signaler.
    """

    orphans: dict[str, str] = field(default_factory=dict)
    inspected: bool = False
    reason: str = ""


def find_orphan_domains(repo_meta: RepoMetadata) -> OrphanScan:
    """Les machines déclarées qui existent sur l'hyperviseur sans être au state.

    Cas vécu, reproduit sur une Ubuntu neuve : ``libvirt_domain`` échoue au
    démarrage. Le provider a déjà **défini** le domaine, mais ne l'enregistre
    pas dans le state. ``terraform destroy`` n'a donc rien à supprimer et sort
    en succès, tandis que tout ``apply`` suivant échoue sur « domain already
    exists ». Sans ce garde-fou, le premier échec est sans retour pour qui ne
    connaît pas ``virsh undefine``.

    Ne considère que les ``infra.hosts[].name`` du ``meta.yml`` courant : une
    machine que ce dépôt ne déclare pas n'est jamais nommée, donc jamais
    proposée au retrait.
    """
    infra = repo_meta.infra
    if not infra.hosts:
        return OrphanScan()
    try:
        provider = infra.require_provider()
    except ProviderUnresolved:
        return OrphanScan()
    if not libvirt.supports_domain_state(provider):
        return OrphanScan()

    state_file = (
        _xdg_state_home() / "dsoxlab" / repo_meta.id / "terraform" / provider
        / "terraform.tfstate"
    )
    in_state = _domains_in_state(state_file)
    if in_state is None:
        return OrphanScan(reason=str(state_file))

    try:
        presents = libvirt.existing_domains(h.name for h in infra.hosts)
    except CommandError as exc:
        return OrphanScan(reason=exc.result.stderr.strip() or str(exc))

    # Le state nomme les machines par leur FQDN, l'hyperviseur peut les porter
    # sous leur nom court sur une infrastructure ancienne : les deux formes
    # comptent comme « connue du state ».
    return OrphanScan(
        orphans={
            fqdn: domain
            for fqdn, domain in presents.items()
            if fqdn not in in_state and domain not in in_state
        },
        inspected=True,
    )


def other_active_providers(repo_meta: RepoMetadata) -> list[str]:
    """Autres providers candidats ayant de l'infra active (state non vide).

    incus, KVM (et les autres providers locaux) dérivent le nom de réseau et
    le subnet du lab de ``meta.yml`` : ils occupent le **même** bridge et le
    **même** CIDR, donc ne peuvent pas coexister sur une même machine. Avant
    un provision, on détecte un provider concurrent déjà debout pour guider
    l'apprenant (il doit ``dsoxlab destroy`` l'autre d'abord) plutôt que de le
    laisser buter sur l'erreur Terraform « Network is already in use ».

    Retourne la liste des providers concurrents actifs (hors provider courant).
    """
    try:
        current = repo_meta.infra.require_provider()
    except ProviderUnresolved:
        return []
    candidates = repo_meta.infra.providers_available or [current]
    base = _xdg_state_home() / "dsoxlab" / repo_meta.id / "terraform"
    return [
        prov
        for prov in candidates
        if prov != current
        and _state_has_resources(base / prov / "terraform.tfstate")
    ]


def _aligner_autostart_kvm(
    repo_meta: RepoMetadata, target_hosts: list[str] | None = None
) -> list[str]:
    """Aligne le démarrage avec l'hôte des domaines KVM sur ``infra.autostart``.

    Le template fige ``autostart`` (``lifecycle { ignore_changes }``) : le
    provider ``dmacvicar/libvirt`` 0.9.7 échoue sur cette mise à jour quand le
    domaine tourne (mesuré le 2026-11-16, issue #377). Terraform le pose donc à
    la création, et c'est ici qu'une stack déjà montée prend la valeur du
    ``meta.yml`` : avant 0.9.5, toutes ses machines démarraient avec l'hôte.

    Rejoué à chaque ``provision``, idempotent : ``virsh autostart`` sur un
    domaine déjà dans l'état voulu ne change rien. Seuls les domaines qui
    existent sont visés, un hôte optionnel absent n'en a pas. Hors kvm, rien :
    incus applique ``boot.autostart`` lui-même. Un refus ne casse pas le
    provision, mais il se dit, à l'écran : une machine qui redémarrera seule
    est exactement ce que l'utilisateur croit avoir écarté.
    """
    if repo_meta.infra.provider != "kvm":
        return []
    try:
        definis = set(libvirt.list_domains())
    except CommandError as exc:
        logger.warning("autostart not aligned, virsh unreachable: %s", exc)
        return [_("provision_autostart_virsh_unreachable", error=str(exc))]
    voulu = repo_meta.infra.autostart
    avertissements: list[str] = []
    for _index, host in hotes_actifs(repo_meta, demandes=target_hosts):
        if host.name not in definis:
            continue
        args = ["autostart", host.name] if voulu else ["autostart", "--disable", host.name]
        res = libvirt.run_virsh(args, check=False)
        if res.ok:
            logger.info("autostart %s on %s", "enabled" if voulu else "disabled", host.name)
            continue
        erreur = (res.stderr or res.stdout).strip()
        logger.warning("autostart refused for %s: %s", host.name, erreur)
        avertissements.append(_("provision_autostart_refused", host=host.name, error=erreur))
    return avertissements


def _ensure_kvm_dhcp_leases(
    repo_meta: RepoMetadata, target_hosts: list[str] | None = None
) -> list[str]:
    """Pose à chaud les baux DHCP statiques manquants d'un réseau KVM existant.

    Le provider ``dmacvicar/libvirt`` ne sait pas mettre à jour un réseau :
    modifier ``ips[].dhcp.hosts`` (ajout/retrait d'un host) le pousse à recréer
    le réseau (issue #468), ce qui échoue en « element N has vanished » et
    couperait la connectivité des VMs déjà attachées. Le template pose donc
    ``lifecycle { ignore_changes = [ips] }`` sur ``libvirt_network.lab`` :
    Terraform crée le réseau une fois avec les baux de la liste initiale, puis
    n'y touche plus. Cette fonction ajoute les baux des hosts déclarés ENSUITE,
    à chaud, via ``virsh net-update … --live --config``, avant l'apply des
    domaines.

    No-op hors provider kvm, ou si le réseau n'existe pas encore (Terraform le
    crée alors lui-même avec tous ses baux). Best-effort : une entrée déjà
    présente ou un ``virsh`` qui échoue ne bloque pas le provision (Terraform
    reste la source de vérité pour la création initiale).

    Les appels passent par :func:`~dsoxlab.infra.libvirt.run_virsh` : un
    ``sudo virsh`` brut sans ``-n`` pendait sur les machines où sudo demande un
    mot de passe (la sortie est capturée, le prompt n'a aucun terminal), et
    échouait toujours sur celles configurées par groupe ``libvirt`` sans droits
    sudo — le bail n'était jamais posé, et l'hôte mourait plus tard en
    « injoignable » sans cause visible.

    Le calcul MAC/IP DOIT rester aligné sur le template kvm
    (``main.tf`` : préfixe MAC ``52:54:<h0>:<h1>:00`` dérivé de
    ``sha256(repo_id)``, dernier octet ``idx+16`` ; ``ip = cidrhost(cidr,
    idx+11)``), idx étant la position dans ``infra.hosts``.

    Returns:
        Les avertissements **déjà traduits** à afficher à l'utilisateur : un
        par bail refusé. Best-effort ne veut pas dire muet.
    """
    infra = repo_meta.infra
    if infra is None or getattr(infra, "provider", None) != "kvm" or not infra.network:
        return []
    # check=False : « le réseau n'existe pas encore » est un cas NORMAL, et
    # virsh le dit par un code retour. C'est une branche, pas une panne.
    try:
        dump = libvirt.run_virsh(["net-dumpxml", infra.network], check=False)
    except CommandError:
        # virsh absent ou muet : rien à poser à chaud, Terraform dira lui-même
        # ce qui l'empêche de créer le réseau.
        return []
    if not dump.ok:
        return []  # réseau pas encore créé : Terraform le posera avec ses baux
    existing = {m.lower() for m in re.findall(r"mac='([^']+)'", dump.stdout)}
    try:
        network = ipaddress.ip_network(infra.cidr or "10.10.10.0/24", strict=False)
    except ValueError:
        return []
    # Même dérivation que le template kvm (locals.mac_prefix) : deux octets du
    # hash du repo.id isolent les MAC entre dépôts. Doit rester synchronisé.
    digest = hashlib.sha256(repo_meta.id.encode("utf-8")).hexdigest()
    mac_prefix = f"52:54:{digest[0:2]}:{digest[2:4]}:00"
    wanted = {h.name for _, h in hotes_actifs(repo_meta, demandes=target_hosts)}
    avertissements: list[str] = []
    for idx, host in enumerate(infra.hosts):  # liste complète : l'index stable
        if host.name not in wanted:
            continue
        mac = f"{mac_prefix}:{idx + 16:02x}"
        if mac.lower() in existing:
            continue
        ip = str(network.network_address + idx + 11)
        entry = f"<host mac='{mac}' name='{host.name}' ip='{ip}'/>"
        # check=False : best-effort assumé (voir la docstring), Terraform reste
        # la source de vérité pour la création initiale du réseau.
        try:
            res = libvirt.run_virsh(
                ["net-update", infra.network,
                 "add-last", "ip-dhcp-host", entry, "--live", "--config"],
                check=False,
            )
        except CommandError as exc:
            res = exc.result
        if res.ok:
            logger.info("DHCP lease added live: %s -> %s (%s)", host.name, ip, mac)
        else:
            # Best-effort ne veut pas dire muet. Sans ce bail, l'hôte n'obtiendra
            # pas son IP et l'attente échouera plus tard sur un « injoignable »
            # qui ne dira jamais pourquoi. On continue, mais on le dit — à
            # l'écran, via l'appelant : un logger.warning que personne ne lit
            # est un silence.
            erreur = (res.stderr or res.stdout).strip()
            logger.warning(
                "DHCP lease refused for %s (%s): %s", host.name, mac, erreur,
            )
            avertissements.append(
                _("provision_lease_refused", host=host.name, mac=mac, error=erreur)
            )
    return avertissements


def apply(
    repo_meta: RepoMetadata,
    *,
    auto_approve: bool = True,
    on_event: Callable[[dict[str, Any]], None] | None = None,
    targets: list[str] | None = None,
    target_hosts: list[str] | None = None,
) -> ProvisionResult:
    """Lance ``terraform apply`` et retourne les outputs.

    Args:
        repo_meta: contrat dsoxlab du dépôt fournisseur.
        auto_approve: ``-auto-approve`` (par défaut, on est en lab).
        on_event: callback optionnel appelé pour chaque événement JSON
            émis par ``terraform apply -json`` (mode machine-readable
            depuis Terraform 0.15+). Permet à la CLI d'alimenter une
            progress bar. Si None, mode silencieux/standard.
        targets: liste de ressources Terraform à cibler via ``-target=…``.
            Terraform résout automatiquement les dépendances en amont
            (réseau partagé, image de base) — pas besoin de les lister.
            Si None, applique tout le plan.

    Returns:
        ``ProvisionResult`` avec outputs JSON et map FQDN→IP.
    """
    if not is_available():
        raise TerraformNotInstalled(_("err_terraform_missing"))

    tf_dir = workdir(repo_meta)

    # C'est ICI que l'absence de firmware compte, pas à l'écriture des
    # variables : le template kvm désigne son loader (issue #234), donc sans
    # chemin le plan n'a rien à poser. On s'arrête en nommant la cause plutôt
    # que de laisser Terraform échouer sur une variable vide, message que rien
    # ne relie au paquet OVMF manquant.
    #
    # On interroge la sonde, pas le fichier que `write_tfvars` vient d'écrire :
    # dépendre de sa valeur de retour recouplait les deux, et cassait les tests
    # qui la simulent. Le coût est une commande virsh de plus, sur une opération
    # qui va démarrer des machines.
    if repo_meta.infra.provider == "kvm" and not (libvirt.efi_loader() or "").strip():
        raise EfiLoaderUnavailable(_("err_efi_loader_introuvable"))

    write_tfvars(repo_meta, demandes=target_hosts)

    # Le réseau KVM est figé (lifecycle ignore_changes) : on pose ici les baux
    # DHCP des hosts ajoutés après sa création, à chaud, sinon leur VM ne
    # recevrait pas son IP statique. No-op au premier provision (réseau absent)
    # et hors kvm. Voir _ensure_kvm_dhcp_leases.
    avertissements = _ensure_kvm_dhcp_leases(repo_meta, target_hosts)

    # Note : ``init`` n'est PAS appelé automatiquement ici. La CLI
    # ``dsoxlab provision`` l'appelle séparément (avec spinner) pour
    # que le téléchargement du provider soit visible. Si tu utilises
    # ``apply()`` programmatiquement, pense à appeler ``init()`` avant.

    cmd = ["terraform", f"-chdir={tf_dir}", "apply", "-input=false"]
    if auto_approve:
        cmd.append("-auto-approve")
    for t in targets or []:
        cmd.append(f"-target={t}")
    # Scope les ressources dédiées (disques additionnels) aux hôtes ciblés,
    # complément indispensable de -target : sans lui, le for_each extra
    # créerait le disque d'autres hôtes (issue #1). Templates ignorant la
    # variable la déclarent quand même (default []), donc -var est sûr.
    if target_hosts:
        cmd += ["-var", f"target_hosts={json.dumps(target_hosts)}"]
    if on_event is not None:
        cmd.append("-json")
        _stream_terraform(
            cmd, env=_provider_env(repo_meta), on_event=on_event,
            stage=Stage.TERRAFORM_APPLY,
        )
    else:
        with interruptible(Stage.TERRAFORM_APPLY):
            run_command(cmd, timeout=1800, env=_provider_env(repo_meta))

    # Un apply ``-target`` n'évalue pas les outputs racine (comportement
    # documenté de Terraform). Sans outputs, l'inventory (conftest de test,
    # dsoxlab status/ssh) ne peut pas résoudre les IPs des hôtes dont
    # l'adresse vient de l'output ``hosts`` (KVM/libvirt DHCP notamment) →
    # « Aucun host dans l'inventory » pour tout lab de ce provider. On force
    # un refresh-only pour recalculer le map ``hosts`` sans recréer ni
    # détruire de ressource.
    if targets:
        with interruptible(Stage.TERRAFORM_APPLY):
            run_command(
            [
                "terraform",
                f"-chdir={tf_dir}",
                "apply",
                "-refresh-only",
                "-input=false",
                "-auto-approve",
            ],
            timeout=600,
            env=_provider_env(repo_meta),
        )

    result = _read_outputs(tf_dir, env=_provider_env(repo_meta))
    result.warnings.extend(avertissements + _aligner_autostart_kvm(repo_meta, target_hosts))
    return result


#: Délai laissé à Terraform pour mourir sur ``SIGTERM`` avant le ``SIGKILL``.
#: Court : à ce stade l'utilisateur a déjà demandé deux fois l'arrêt.
_DELAI_SIGKILL_S = 5

def _signaler_interruption(
    on_event: Callable[[dict[str, Any]], None], rang: int
) -> None:
    """Prévient l'appelant qu'un Ctrl-C a été reçu (1er ou 2e)."""
    try:
        on_event({"type": EVENT_INTERRUPT, "count": rang})
    except Exception:  # un affichage ne casse pas un arrêt
        logger.exception("on_event callback failed")


def _arreter_terraform(
    proc: subprocess.Popen[str],
    drainer: Callable[[], None],
    on_event: Callable[[dict[str, Any]], None],
) -> bool:
    """Arrête Terraform après un Ctrl-C, en deux temps. True si l'arrêt fut dur.

    Premier temps : ``SIGINT`` au fils, et on continue de **drainer sa sortie**
    jusqu'à EOF. Terraform, sur ``SIGINT``, termine la ressource en cours,
    écrit son state et sort : c'est ce qui rend « rejouer la commande » suffisant.
    Cesser de lire son tube au lieu de le drainer le bloquerait dès 64 Ko écrits,
    exactement au moment où on lui demande de finir.

    Second temps, si l'utilisateur insiste : ``SIGTERM`` puis ``SIGKILL``. Le
    state peut alors être partiel, et l'appelant le dit.
    """
    _signaler_interruption(on_event, 1)
    proc.send_signal(signal.SIGINT)
    try:
        drainer()
        proc.wait()
        return False
    except KeyboardInterrupt:
        pass

    _signaler_interruption(on_event, 2)
    proc.terminate()
    try:
        proc.wait(timeout=_DELAI_SIGKILL_S)
    except (KeyboardInterrupt, subprocess.TimeoutExpired):
        proc.kill()
        with suppress(KeyboardInterrupt):
            proc.wait()
    return True


def _stream_terraform(
    cmd: list[str],
    *,
    env: dict[str, str],
    on_event: Callable[[dict[str, Any]], None],
    stage: Stage,
) -> None:
    """Lance terraform en mode -json et streame chaque event vers on_event.

    Stratégie anti-deadlock : stderr est mergé sur stdout
    (``stderr=subprocess.STDOUT``). Cela évite que le buffer pipe
    stderr se sature pendant qu'on lit stdout — un blocage classique
    de ``subprocess.Popen`` qui empêche le process de se terminer.

    Les lignes non-JSON (warnings hors mode -json, messages legacy
    Terraform) sont ignorées par le parseur JSON mais conservées dans
    ``raw_log`` pour reporting d'erreur lisible.

    **Terraform est lancé dans sa propre session** (``start_new_session``), et
    c'est ce qui rend l'interruption pilotable. Dans le même groupe de processus,
    le Ctrl-C du terminal frappait dsoxlab **et** Terraform en même temps :
    impossible de savoir si le fils avait déjà reçu son signal, donc impossible
    de lui en envoyer un second sans risquer de déclencher son arrêt *brutal*
    (le second ``SIGINT`` fait sortir Terraform sans finir la ressource en
    cours). Isolé, le fils ne reçoit que ce que dsoxlab lui envoie, et la
    politique d'arrêt devient déterministe, donc testable.

    Lève ``Interrupted`` si l'utilisateur a interrompu, ``RuntimeError`` si
    rc != 0. Les deux ne se confondent pas : la première n'est pas un échec.
    """
    proc = subprocess.Popen(  # argv construit ici, jamais de shell
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,  # merge pour éviter le deadlock pipe
        text=True,
        bufsize=1,                  # line-buffered
        env=env,
        start_new_session=True,     # cf. docstring : dsoxlab seul maître du signal
    )
    assert proc.stdout is not None  # nosec : Popen avec PIPE garantit non-None
    sortie = proc.stdout

    last_diagnostic = ""
    raw_log_tail: list[str] = []

    def _consommer() -> None:
        """Lit la sortie jusqu'à EOF. Rappelable : reprend là où elle s'arrête."""
        nonlocal last_diagnostic
        for brute in sortie:
            line = brute.rstrip("\n")
            if not line.strip():
                continue
            # Conserve les 50 dernières lignes brutes pour reporting
            raw_log_tail.append(line)
            if len(raw_log_tail) > 50:
                raw_log_tail.pop(0)

            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                # Ligne non-JSON (warnings hors mode -json) — on l'ignore
                # pour les events mais on l'a gardée dans raw_log_tail.
                continue

            # Capture le dernier diagnostic en erreur
            if event.get("@level") == "error" and event.get("type") == "diagnostic":
                diag = event.get("diagnostic", {})
                last_diagnostic = (
                    f"{diag.get('summary', '')}\n{diag.get('detail', '')}".strip()
                )
            try:
                on_event(event)
            except Exception:  # le callback ne doit pas tuer Terraform
                logger.exception("on_event callback failed")

    try:
        _consommer()
        rc = proc.wait()
    except KeyboardInterrupt:
        dur = _arreter_terraform(proc, _consommer, on_event)
        raise Interrupted(stage, hard=dur) from None

    if rc != 0:
        msg = last_diagnostic
        if not msg:
            tail = "\n".join(raw_log_tail[-20:])
            msg = tail or f"terraform exit code {rc}"
        raise RuntimeError(msg)


def destroy(
    repo_meta: RepoMetadata,
    *,
    auto_approve: bool = True,
    on_event: Callable[[dict[str, Any]], None] | None = None,
    targets: list[str] | None = None,
    target_hosts: list[str] | None = None,
) -> None:
    """Lance ``terraform destroy``.

    Si ``on_event`` est fourni, utilise le mode ``-json`` pour streamer
    les événements (cf. apply()). Si ``targets`` est fourni, ne détruit
    que ces ressources (et leurs dépendantes en aval) — utile pour
    rejouer une seule VM sans toucher au réseau ni aux images de base.
    """
    if not is_available():
        raise TerraformNotInstalled(_("err_terraform_missing"))

    tf_dir = workdir(repo_meta)
    # Re-génère le tfvars : Terraform exige les variables même pour
    # destroy (l'état ne contient pas la définition des inputs). Sans
    # ça : "Error: No value for required variable: hosts".
    write_tfvars(repo_meta)

    cmd = ["terraform", f"-chdir={tf_dir}", "destroy", "-input=false"]
    if auto_approve:
        cmd.append("-auto-approve")
    for t in targets or []:
        cmd.append(f"-target={t}")
    # Même scoping qu'à l'apply : sur un destroy --host, ne détruire que le
    # disque additionnel de l'hôte ciblé (le for_each extra est filtré par
    # target_hosts). Vide = tous les hôtes.
    if target_hosts:
        cmd += ["-var", f"target_hosts={json.dumps(target_hosts)}"]
    if on_event is not None:
        cmd.append("-json")
        _stream_terraform(
            cmd, env=_provider_env(repo_meta), on_event=on_event,
            stage=Stage.TERRAFORM_DESTROY,
        )
    else:
        with interruptible(Stage.TERRAFORM_DESTROY):
            run_command(cmd, timeout=1800, env=_provider_env(repo_meta))

    # Nettoyage du tfvars généré : seulement si on a tout détruit
    # (sinon on garde le tfvars pour les prochains apply ciblés).
    if targets is None:
        tfvars = tf_dir / ".dsoxlab.auto.tfvars.json"
        if tfvars.is_file():
            tfvars.unlink()


def retirer_hotes_optionnels(
    repo_meta: RepoMetadata,
    noms: list[str],
    *,
    on_event: Callable[[dict[str, Any]], None] | None = None,
) -> ProvisionResult:
    """Détruit ces hôtes optionnels, et rien d'autre (issue #365).

    Un ``apply`` SANS ``-target``, dont ``var.hosts`` ne porte plus ces hôtes,
    qui réaligne aussi le reste sur la configuration (les hôtes communs restent
    dans ``var.hosts``, donc ne partent jamais). Voir
    docs/decisions/0012-optional-hosts-stable-index.md
    """
    if not is_available():
        raise TerraformNotInstalled(_("err_terraform_missing"))

    tf_dir = workdir(repo_meta)
    # Sans `existants_seulement`, cet apply sans cible créerait les hôtes
    # communs qu'aucun provisionnement n'a encore montés.
    write_tfvars(repo_meta, retires=noms, existants_seulement=True)
    cmd = ["terraform", f"-chdir={tf_dir}", "apply", "-input=false", "-auto-approve"]
    if on_event is not None:
        cmd.append("-json")
        _stream_terraform(
            cmd, env=_provider_env(repo_meta), on_event=on_event,
            stage=Stage.TERRAFORM_DESTROY,
        )
    else:
        with interruptible(Stage.TERRAFORM_DESTROY):
            run_command(cmd, timeout=1800, env=_provider_env(repo_meta))
    return _read_outputs(tf_dir, env=_provider_env(repo_meta))


def host_targets(provider: str, fqdn: str) -> list[str]:
    """Retourne la liste de ressources Terraform à cibler pour un host.

    Permet à ``dsoxlab provision --host <fqdn>`` ou ``destroy --host <fqdn>``
    de ne toucher qu'à une VM (et ses ressources dédiées : disque OS,
    seed cloud-init, ISO cloudinit). Les ressources partagées (réseau,
    images de base, bastion) sont automatiquement gérées par Terraform
    via la résolution de dépendances et restent intactes.

    Args:
        provider: nom du provider (kvm, outscale, ...).
        fqdn: nom du host tel que déclaré dans meta.yml.

    Raises:
        NotImplementedError: si le provider n'expose pas de mapping.
    """
    if provider == "kvm":
        return [
            f'libvirt_domain.host["{fqdn}"]',
            f'libvirt_volume.host["{fqdn}"]',
            f'libvirt_volume.cloudinit["{fqdn}"]',
            f'libvirt_cloudinit_disk.host["{fqdn}"]',
        ]
    if provider == "outscale":
        return [
            f'outscale_vm.host["{fqdn}"]',
        ]
    if provider == "incus":
        # Instance + son volume extra dédié. À l'apply, -target de
        # l'instance suffit à créer le volume (dépendance amont) ; mais au
        # destroy, le volume amont N'EST PAS détruit par -target de la seule
        # instance → on le cible explicitement pour que `destroy --host X`
        # le nettoie. Le for_each extra étant filtré par target_hosts
        # (issue #1), cibler extra["<host sans disque>"] est un no-op bénin.
        return [
            f'incus_instance.host["{fqdn}"]',
            f'incus_storage_volume.extra["{fqdn}"]',
        ]
    raise NotImplementedError(_("err_terraform_host_unsupported", provider=provider))


def get_outputs(repo_meta: RepoMetadata) -> ProvisionResult | None:
    """Retourne les outputs Terraform actuels (sans relancer apply).

    Retourne None si l'état n'existe pas encore.
    """
    try:
        tf_dir = workdir(repo_meta)
    except ProviderNotImplemented:
        return None

    state = tf_dir / "terraform.tfstate"
    if not state.is_file():
        return None

    try:
        env = _provider_env(repo_meta)
    except creds_mod.CredentialsNotFound:
        env = None  # best-effort lecture sans credentials
    return _read_outputs(tf_dir, env=env)


def _read_outputs(tf_dir: Path, *, env: dict[str, str] | None = None) -> ProvisionResult:
    """Lit ``terraform output -json`` et extrait la map hosts."""
    result = run_command(
        ["terraform", "-chdir=" + str(tf_dir), "output", "-json"],
        check=False,
        env=env,
    )

    outputs: dict[str, dict[str, Any]] = {}
    if not result.ok:
        # Un échec de lecture n'est pas une absence d'infrastructure. Le taire
        # faisait annoncer « rien n'est provisionné » sur une stack debout, et
        # proposer un `provision` qui l'aurait dupliquée.
        logger.warning(
            "'terraform output -json' failed in %s: %s. What is running cannot "
            "be read; a plugin cache emptied since the apply is the usual "
            "cause, and 'terraform init' reinstalls the providers.",
            tf_dir,
            (result.stderr or result.stdout).strip()[:300],
        )
    elif result.stdout.strip():
        try:
            outputs = json.loads(result.stdout)
        except json.JSONDecodeError:
            logger.warning("Output of 'terraform output -json' is not parsable.")

    hosts_output = outputs.get("hosts", {}).get("value", {})
    hosts: dict[str, str] = {
        str(name): str(ip) for name, ip in (hosts_output or {}).items()
    }

    return ProvisionResult(outputs=outputs, hosts=hosts)


#: Le fichier qu'écrit `terraform init`, et qui dit quelle version de chaque
#: provider tourne réellement. La contrainte du template (`~> 0.9`) ne le dit
#: pas : deux postes qui l'honorent tous les deux peuvent avoir des versions
#: différentes, et c'est précisément ce que l'issue #234 a demandé de comparer
#: à la main faute que l'outil le dise.
_LOCK = ".terraform.lock.hcl"

_PROVIDER_EPINGLE = re.compile(
    r'provider\s+"[^"]*?/(?P<nom>[^"/]+)"\s*\{[^}]*?version\s*=\s*"(?P<version>[^"]+)"',
    re.DOTALL,
)


def providers_epingles(repo_meta: RepoMetadata) -> dict[str, str]:
    """Les providers Terraform en place pour ce dépôt, avec leur version.

    Vide tant que ``provision`` n'a jamais tourné : le verrou n'existe qu'après
    le premier ``terraform init``. Ce n'est pas une anomalie, et l'appelant le
    dit ainsi plutôt que de laisser croire à un défaut.

    Ne lève jamais : un diagnostic qui plante en cherchant à diagnostiquer est le
    pire des cas, il emporte la commande qui l'appelle.
    """
    lock = workdir(repo_meta) / _LOCK
    try:
        contenu = lock.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return {}

    return {
        correspondance.group("nom"): correspondance.group("version")
        for correspondance in _PROVIDER_EPINGLE.finditer(contenu)
    }
