"""KVM s'installe par `qemu-system-x86` sur Debian et Ubuntu, jamais par `qemu-kvm` (#496).

Sur Ubuntu 26.04, `qemu-kvm` n'est plus qu'un paquet virtuel à deux fournisseurs
(`qemu-system-x86` et `qemu-system-x86-hwe`) : apt refuse de choisir, et
`doctor --fix` s'arrêtait sur « Package 'qemu-kvm' has no installation
candidate ». Mesuré le 2026-12-18 dans des conteneurs jetables :
`qemu-system-x86` s'installe sur Ubuntu 26.04, 24.04 et 22.04 comme sur
Debian 13 et 12, où `qemu-kvm` ne faisait déjà qu'y mener.

La famille RedHat garde `qemu-kvm`, qui y est un vrai paquet.
"""

from __future__ import annotations

from typing import Any

import yaml

from dsoxlab.services.doctor_controles import remedes
from dsoxlab.services.doctor_controles.remedes import Famille
from dsoxlab.templates import template_root


def _taches_du_poste() -> list[dict[str, Any]]:
    jeu = yaml.safe_load((template_root() / "ansible" / "poste.yml").read_text(encoding="utf-8"))
    taches: list[dict[str, Any]] = []
    for play in jeu:
        taches.extend(play.get("tasks", []))
    return taches


def _paquets(tache: dict[str, Any]) -> list[str]:
    module = tache.get("ansible.builtin.apt") or tache.get("ansible.builtin.dnf") or {}
    nom = module.get("name", [])
    return [nom] if isinstance(nom, str) else list(nom)


def test_le_playbook_du_poste_installe_qemu_system_x86_sur_debian_et_ubuntu() -> None:
    tache = next(t for t in _taches_du_poste() if t.get("name") == "Installer KVM et libvirt (Debian, Ubuntu)")
    paquets = _paquets(tache)
    assert "qemu-system-x86" in paquets
    assert "qemu-kvm" not in paquets


def test_le_playbook_du_poste_garde_qemu_kvm_sur_la_famille_redhat() -> None:
    tache = next(t for t in _taches_du_poste() if t.get("name") == "Installer KVM et libvirt (famille RedHat)")
    assert "qemu-kvm" in _paquets(tache)


def test_la_commande_affichee_par_doctor_installe_qemu_system_x86() -> None:
    ubuntu = remedes.Systeme(famille=Famille.DEBIAN, identifiant="ubuntu", nom="Ubuntu 26.04.1 LTS")
    kvm = remedes.remede("kvm", ubuntu)
    assert kvm is not None
    assert kvm.lignes == ("sudo apt install libvirt-clients libvirt-daemon-system qemu-system-x86",)


def test_la_commande_affichee_par_doctor_garde_qemu_kvm_sur_almalinux() -> None:
    alma = remedes.Systeme(famille=Famille.RHEL, identifiant="almalinux", nom="AlmaLinux 10")
    kvm = remedes.remede("kvm", alma)
    assert kvm is not None
    assert kvm.lignes[0] == "sudo dnf install libvirt qemu-kvm"
