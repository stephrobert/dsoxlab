"""Templates de provisioning packagés avec dsoxlab.

Le framework livre **tout le code de création** des labs (Terraform
modules par provider, cloud-init par distribution). Les dépôts
fournisseurs (linux-training, ansible-training, …) ne contiennent
que des **labs déclaratifs** (lab.yaml, setup.yaml, cleanup.yaml,
solution.yaml).

À chaque ``dsoxlab provision``, dsoxlab :

1. Lit ``meta.yml: infra.provider`` du dépôt fournisseur courant.
2. Copie ``templates/terraform/<provider>/*.tf`` vers
   ``~/.local/state/dsoxlab/<repo-id>/terraform/<provider>/``
   (work-dir XDG isolé par dépôt).
3. Génère ``<work-dir>/.dsoxlab.auto.tfvars.json`` depuis
   ``meta.yml: infra.hosts[]`` + ``providers.<provider>``.
4. Lance ``terraform -chdir=<work-dir> {init,apply,...}``.

Contrat invariant que tout template provider doit respecter :

- Inputs (variables.tf) : ``network_name``, ``network_cidr``,
  ``hosts`` (liste), ``provider_config`` (map d'overrides).
- Outputs (outputs.tf) : ``hosts`` (map FQDN → IP),
  ``bastion`` (objet ou null) — voir templates/terraform/README.md.

Les playbooks Ansible des labs (setup/cleanup/solution) ciblent le
groupe ``lab_target`` injecté dynamiquement par dsoxlab — ils sont
strictement portables entre providers.
"""

from __future__ import annotations

from pathlib import Path

from ..i18n import _


def template_root() -> Path:
    """Retourne la racine des templates packagés (dsoxlab/templates/)."""
    return Path(__file__).parent.resolve()


def demo_catalog() -> Path:
    """Le catalogue de démonstration packagé avec l'outil.

    C'est la seule exception à l'anti-pattern « ne pas embarquer de templates de
    labs », et elle est bornée : son unique lab porte sur dsoxlab lui-même, la
    boucle run / course / challenge / hint / check. Un lab Linux ou Terraform
    ici serait le début du couplage que le projet s'interdit.

    Il existe pour que l'outil se démontre sans rien cloner, sans hyperviseur et
    sans Docker : entre l'installation et le premier lab joué, il n'y avait
    sinon qu'une connaissance implicite, celle de savoir que les labs vivent
    ailleurs.
    """
    return template_root() / "demo"


def licence(nom: str = "cc-by-4.0") -> Path:
    """Le texte NU d'une licence, à copier tel quel dans un catalogue.

    Nu, et c'est la contrainte : GitHub ne reconnaît une licence qu'à son texte
    officiel sans en-tête. Un paragraphe d'attribution ajouté au-dessus rend le
    fichier méconnaissable, le dépôt est rapporté en `NOASSERTION`, et le
    contrôle License de Scorecard tombe de 10 à 9. L'attribution va donc dans
    le README, pas ici.
    """
    return template_root() / "licences" / f"{nom}.txt"


def plumber_config() -> Path:
    """La configuration Plumber qu'un catalogue neuf reçoit en `.plumber.yaml`.

    L'action Plumber refuse de tourner sans ce fichier. Il est repris du
    catalogue cloud, et ne porte rien de propre à un catalogue : les contrôles
    portent sur la CI (actions épinglées, sources autorisées, images), pas sur
    ce que les labs enseignent. C'est une donnée, comme la licence.
    """
    return template_root() / "plumber" / "plumber.yaml"


def catalogues_manifeste() -> Path:
    """Le manifeste des catalogues connus, packagé avec l'outil.

    C'est une **donnée**, pas de la logique : le moteur y lit des noms, des URL
    et des descriptions, sans jamais en tirer de décision propre à un domaine.
    L'agnosticisme tient à cette frontière, et un `if id == "linux"` dans le
    code la romprait.

    Packagé plutôt que distant, parce qu'un registre est un service à héberger
    et à maintenir disponible pour trois catalogues, et parce qu'un fichier
    versionné se révise en pull request : proposer un catalogue tiers devient
    une contribution ordinaire.
    """
    return template_root() / "catalogues.yml"


def terraform_template(provider: str) -> Path:
    """Retourne le chemin du template Terraform pour un provider.

    Args:
        provider: nom du provider (``kvm`` ou ``incus``).

    Returns:
        Chemin du dossier contenant les fichiers ``.tf``.

    Raises:
        FileNotFoundError: si aucun template n'existe pour ce provider.
    """
    path = template_root() / "terraform" / provider
    if provider not in providers_packages():
        raise FileNotFoundError(_(
            "err_template_terraform_missing",
            provider=provider,
            available=list(providers_packages()),
        ))
    return path


def providers_packages() -> tuple[str, ...]:
    """Les providers dont dsoxlab embarque le modèle Terraform, triés.

    Un provider existe par son ``main.tf``, pas par son répertoire : un
    ``terraform init`` lancé sur place laisse un ``.terraform/`` ignoré par Git,
    et un répertoire qui ne contient plus que ce cache ne doit pas faire croire
    que le provider est toujours là. C'est le cas d'Outscale, retiré le
    2026-12-19, sur un poste où son modèle avait été initialisé.
    """
    racine = template_root() / "terraform"
    return tuple(sorted(p.name for p in racine.iterdir() if (p / "main.tf").is_file()))


def cloud_init_template(distro: str) -> Path:
    """Retourne le chemin du template cloud-init pour une distribution.

    Args:
        distro: ``almalinux``, ``ubuntu``, ``opensuse``, ``debian``…

    Returns:
        Chemin du fichier ``.yaml.tmpl``.

    Raises:
        FileNotFoundError: si pas de template pour cette distribution.
    """
    path = template_root() / "cloud-init" / f"{distro}.yaml.tmpl"
    if not path.is_file():
        raise FileNotFoundError(_(
            "err_template_cloud_init_missing",
            distro=distro,
            available=sorted(
                p.stem.replace(".yaml", "")
                for p in (template_root() / "cloud-init").glob("*.yaml.tmpl")
            ),
        ))
    return path
