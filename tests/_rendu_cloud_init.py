"""Rendu des templates cloud-init pour les tests qui tournent sans Terraform.

Le job pytest de la CI n'a pas de binaire ``terraform``. Ce rendu applique donc
lui-même les deux variables et la seule directive des templates, le test du
domaine de l'issue #413. ``tests/test_cloud_init_fqdn.py`` vérifie, là où
Terraform existe, que ce rendu donne exactement le texte de ``templatefile``.
"""

from __future__ import annotations

import re

from dsoxlab.templates import cloud_init_template

# `~}` retire le saut de ligne qui suit la directive, comme dans Terraform.
_SI_DOMAINE = re.compile(
    r'%\{ if strcontains\(hostname, "\."\) ~\}\n(.*?)%\{ else ~\}\n(.*?)%\{ endif ~\}\n',
    re.DOTALL,
)


def rendre(stem: str, hostname: str, ssh_pubkey: str) -> str:
    texte = cloud_init_template(stem).read_text(encoding="utf-8")
    texte = _SI_DOMAINE.sub(lambda m: m.group(1) if "." in hostname else m.group(2), texte)
    return texte.replace("${hostname}", hostname).replace("${ssh_pubkey}", ssh_pubkey)
