"""Installer Zellij pour ``doctor --fix`` : la release officielle, somme vérifiée.

Zellij n'est dans aucun dépôt de base des distributions que dsoxlab éprouve
(Ubuntu 24.04 : ``apt-cache policy zellij`` ne trouve aucun candidat). On
télécharge donc le binaire statique de la release épinglée dans
``remedes.VERSION_ZELLIJ``, on contrôle sa somme SHA256, puis on le pose dans
``~/.local/bin``. Rien n'exige ``sudo``.

Le fichier ``.sha256sum`` de la release donne la somme du binaire extrait, pas
celle de l'archive (mesuré sur la 0.45.1). La comparaison se fait donc après
l'extraction, sur les octets qui seront réellement installés.

La séquence reproduit mot pour mot celle que ``doctor`` affiche : un lecteur qui
préfère la jouer à la main obtient le même résultat.
"""

from __future__ import annotations

import hashlib
import io
import platform
import tarfile
import urllib.error
import urllib.request
from pathlib import Path

from ..i18n import _
from .doctor_controles.remedes import VERSION_ZELLIJ

_ADRESSE = "https://github.com/zellij-org/zellij/releases/download"
_DELAI = 60
#: Le binaire pèse environ 50 Mo : au-delà, ce n'est pas lui.
_TAILLE_MAX = 200 * 1024 * 1024
_ARCHITECTURES = frozenset({"x86_64", "aarch64"})


def dossier_d_installation() -> Path:
    """``~/.local/bin`` : le dossier utilisateur que ``uv tool`` et ``mise`` partagent."""
    return Path.home() / ".local" / "bin"


def _telecharger(adresse: str) -> bytes:
    requete = urllib.request.Request(adresse, headers={"User-Agent": "dsoxlab-doctor"})  # noqa: S310
    with urllib.request.urlopen(requete, timeout=_DELAI) as reponse:  # noqa: S310
        corps: bytes = reponse.read(_TAILLE_MAX + 1)
    if len(corps) > _TAILLE_MAX:
        raise ValueError(_("zellij_install_trop_gros"))
    return corps


def _binaire(archive: bytes) -> bytes:
    """Le fichier ``zellij`` de l'archive, lu en mémoire : rien n'est extrait sur le disque."""
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as tar:
        for membre in tar.getmembers():
            if membre.isfile() and Path(membre.name).name == "zellij":
                flux = tar.extractfile(membre)
                if flux is not None:
                    return flux.read()
    raise ValueError(_("zellij_install_archive_sans_binaire"))


def installer(version: str = VERSION_ZELLIJ, *, dossier: Path | None = None) -> str | None:
    """Installe Zellij ; rend ``None`` si tout va bien, sinon le message d'échec."""
    systeme = platform.system()
    if systeme != "Linux":
        # La release téléchargée est un binaire Linux (musl). Sur macOS Intel,
        # `machine` vaut x86_64 et passait le contrôle d'architecture : on
        # aurait posé un exécutable que le système ne sait pas lancer.
        return _("zellij_install_systeme", systeme=systeme or "?")
    machine = platform.machine()
    if machine not in _ARCHITECTURES:
        return _("zellij_install_architecture", machine=machine)
    nom = f"zellij-{machine}-unknown-linux-musl"
    base = f"{_ADRESSE}/v{version}/{nom}"
    try:
        archive = _telecharger(f"{base}.tar.gz")
        somme = _telecharger(f"{base}.sha256sum").decode("ascii", "replace").split()
        binaire = _binaire(archive)
    except (OSError, urllib.error.URLError, tarfile.TarError, ValueError) as exc:
        return _("zellij_install_echec", detail=str(exc))
    attendue = somme[0] if somme else ""
    obtenue = hashlib.sha256(binaire).hexdigest()
    if attendue != obtenue:
        return _("zellij_install_somme", attendue=attendue or "?", obtenue=obtenue)
    cible = (dossier or dossier_d_installation()) / "zellij"
    try:
        cible.parent.mkdir(parents=True, exist_ok=True)
        provisoire = cible.with_name(".zellij.dsoxlab")
        provisoire.write_bytes(binaire)
        provisoire.chmod(0o755)
        provisoire.replace(cible)
    except OSError as exc:
        return _("zellij_install_echec", detail=str(exc))
    return None
