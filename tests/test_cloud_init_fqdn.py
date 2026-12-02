"""Le fqdn posé par cloud-init ne double pas le domaine (issue #413).

Les noms du ``meta.yml`` portent déjà leur domaine (``alma-rhcsa-1.lab``), et
les templates kvm et incus les passent tels quels à cloud-init. Les trois
templates ajoutaient ``.lab`` pour construire le ``fqdn`` : la machine se
présentait en ``alma-rhcsa-1.lab.lab`` dans ``hostname -f`` et ``/etc/hosts``.
Outscale, lui, passe le nom court et doit continuer de recevoir ``.lab``.

Le rendu passe par le ``templatefile`` de Terraform lui-même, celui que
``provision`` exécute : lire le fichier et y chercher une chaîne ne dirait pas
ce que Terraform en fait. Sans binaire ``terraform``, le test est sauté, et le
job « Terraform templates » de la CI rejoue le même contrôle avec le binaire.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

from dsoxlab.templates import template_root

from ._rendu_cloud_init import rendre

TEMPLATES = ("almalinux", "debian", "ubuntu")

pytestmark = pytest.mark.skipif(shutil.which("terraform") is None, reason="terraform absent")


def _terraform(stem: str, hostname: str, ssh_pubkey: str, tmp_path: Path) -> str:
    """Le texte que rend le ``templatefile`` de Terraform pour ce template."""
    chemin = template_root() / "cloud-init" / f"{stem}.yaml.tmpl"
    variables = f"{{ hostname = {json.dumps(hostname)}, ssh_pubkey = {json.dumps(ssh_pubkey)} }}"
    sortie = subprocess.run(
        ["terraform", "console"],
        input=f"jsonencode(templatefile({json.dumps(str(chemin))}, {variables}))",
        capture_output=True,
        text=True,
        check=True,
        cwd=tmp_path,
        timeout=60,
    ).stdout
    # `terraform console` rend la chaîne JSON entre guillemets HCL : un premier
    # décodage donne le JSON, le second le texte du cloud-config.
    texte = json.loads(json.loads(sortie))
    assert isinstance(texte, str)
    return texte


def _rendre(stem: str, hostname: str, tmp_path: Path) -> dict[str, object]:
    rendu = yaml.safe_load(_terraform(stem, hostname, "ssh-ed25519 AAAA test", tmp_path))
    assert isinstance(rendu, dict)
    return rendu


@pytest.mark.parametrize("stem", TEMPLATES)
def test_un_nom_qualifie_garde_son_domaine(stem: str, tmp_path: Path) -> None:
    rendu = _rendre(stem, "alma-rhcsa-1.lab", tmp_path)
    assert rendu["fqdn"] == "alma-rhcsa-1.lab"
    assert rendu["hostname"] == "alma-rhcsa-1.lab"


@pytest.mark.parametrize("stem", TEMPLATES)
def test_un_nom_court_recoit_lab(stem: str, tmp_path: Path) -> None:
    rendu = _rendre(stem, "web1", tmp_path)
    assert rendu["fqdn"] == "web1.lab"
    assert rendu["hostname"] == "web1"


@pytest.mark.parametrize("stem", TEMPLATES)
def test_le_rendu_reste_un_cloud_config(stem: str, tmp_path: Path) -> None:
    rendu = _rendre(stem, "alma-rhcsa-1.lab", tmp_path)
    assert rendu["manage_etc_hosts"] is True
    assert rendu["users"]


@pytest.mark.parametrize("hostname", ["alma-rhcsa-1.lab", "web1"])
@pytest.mark.parametrize("stem", TEMPLATES)
def test_le_rendu_des_tests_est_celui_de_terraform(
    stem: str, hostname: str, tmp_path: Path
) -> None:
    """Le rendu sans Terraform des autres tests ne s'écarte pas du vrai."""
    assert rendre(stem, hostname, "k") == _terraform(stem, hostname, "k", tmp_path)
