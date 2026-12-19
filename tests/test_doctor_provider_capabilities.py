"""La recommandation de provider n'impose plus un hyperviseur inutilisable (#411).

Deux postes réels l'ont motivée : un poste où Incus marche déjà, à qui `doctor`
proposait d'installer KVM, et un poste sans virtualisation matérielle (WSL, VM
sans virtualisation imbriquée), à qui il proposait KVM quand même, pour un
`--fix` qui l'installait en vain.

Les sondes virsh et incus ne sont jamais jouées ici : elles sont passées.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from dsoxlab.models import InfraDefinition, RepoMetadata
from dsoxlab.models.lab import (
    LabDefinition,
    RuntimeConfig,
    RuntimeType,
    Target,
    ValidationConfig,
)
from dsoxlab.services import doctor


def _sondes(kvm: bool, incus: bool) -> dict[str, doctor.Check]:
    return {
        "kvm": doctor._check("kvm", kvm, "sonde"),
        "incus": doctor._check("incus", incus, "sonde"),
    }


@pytest.fixture
def poste_linux(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Un Linux x86_64 dont /dev/kvm existe et s'ouvre."""
    device = tmp_path / "kvm"
    device.touch()
    monkeypatch.setattr(doctor, "_KVM_DEVICE", device)
    monkeypatch.setattr(doctor.platform, "system", lambda: "Linux")
    monkeypatch.setattr(doctor.platform, "machine", lambda: "x86_64")
    monkeypatch.setattr(doctor.os, "access", lambda *args: True)
    return device


def test_un_incus_qui_marche_passe_avant_un_kvm_a_installer(poste_linux: Path) -> None:
    assert doctor.provider_recommande(["kvm", "incus"], _sondes(False, True)) == "incus"


def test_un_kvm_qui_marche_reste_recommande(poste_linux: Path) -> None:
    assert doctor.provider_recommande(["incus", "kvm"], _sondes(True, True)) == "incus"
    assert doctor.provider_recommande(["kvm", "incus"], _sondes(True, True)) == "kvm"


def test_rien_d_installe_kvm_reste_le_premier_choix(poste_linux: Path) -> None:
    assert doctor.provider_recommande(["incus", "kvm"], _sondes(False, False)) == "kvm"


def test_un_kvm_sans_droit_sur_le_peripherique_ne_marche_pas_encore(
    poste_linux: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Le droit compte pour KVM (qemu sous le compte de l'utilisateur), pas pour
    Incus, dont le démon ouvre /dev/kvm en root."""
    monkeypatch.setattr(doctor.os, "access", lambda *args: False)
    assert doctor.provider_recommande(["kvm", "incus"], _sondes(True, True)) == "incus"


def test_sans_virtualisation_seul_un_provider_distant_est_propose(
    poste_linux: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    poste_linux.unlink()
    monkeypatch.setattr(doctor, "providers_packages", lambda: ("incus", "kvm", "nuage"))
    assert doctor.provider_recommande(["kvm", "incus", "nuage"], _sondes(True, True)) == "nuage"
    assert doctor.provider_recommande(["kvm", "incus"], _sondes(True, True)) == ""


def test_aucun_candidat_aucune_recommandation() -> None:
    assert doctor.provider_recommande([], _sondes(False, False)) == ""


def test_kvm_ecarte_sur_une_architecture_que_ses_images_ne_servent_pas(
    poste_linux: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(doctor.platform, "machine", lambda: "riscv64")
    assert doctor.provider_recommande(["kvm", "incus"], _sondes(False, False)) == "incus"
    assert doctor.provider_recommande(["kvm"], _sondes(False, False)) == ""


# ── le diagnostic complet sur un poste sans virtualisation ────────────────


def _catalogue_vm(candidats: list[str]) -> RepoMetadata:
    return RepoMetadata(
        id="demo", category="demo",
        infra=InfraDefinition(provider="", providers_available=candidats),
    )


def _lab_vm() -> LabDefinition:
    return LabDefinition(
        id="a", title="a", level="l1", skills=["s"],
        runtime=RuntimeConfig(type=RuntimeType.VM, targets=[Target(name="t", host="n.lab")]),
        distros=["alma10"], doc_url="https://example.test/doc",
        validation=ValidationConfig(),
    )


@pytest.fixture
def poste_sans_virtualisation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(doctor, "_KVM_DEVICE", tmp_path / "absent")
    monkeypatch.setattr(doctor.platform, "system", lambda: "Linux")
    monkeypatch.setattr(doctor, "_hypervisor_checks", lambda: _sondes(False, False))
    monkeypatch.setattr(doctor, "get_all_labs", lambda root: [_lab_vm()])


def test_le_diagnostic_dit_pourquoi_aucun_provider_ne_convient(
    tmp_path: Path, poste_sans_virtualisation: None
) -> None:
    report = doctor.collect_checks(tmp_path, _catalogue_vm(["kvm", "incus"]))
    a_savoir = {c.key: c for c in report.a_savoir}

    # La cause est dite, dans « À savoir » : aucune commande ne la corrige ici.
    assert "hw_virt" in a_savoir and not a_savoir["hw_virt"].ok
    # Aucune invite à choisir un provider qui ne marcherait pas.
    assert a_savoir["provider"].hint is None
    # L'écran sans `-v` ne montre pas les notes : la ligne le dit elle-même.
    assert "kvm, incus" in a_savoir["provider"].detail
    assert a_savoir["provider"].detail != doctor._(
        "detail_provider_unresolved", candidates="kvm, incus"
    )
    requis = {c.key for c in report.required}
    assert not requis & {"provider", "hw_virt", "kvm", "incus"}
    assert report.provider == ""
    assert doctor._("doctor_note_aucun_provider_compatible") in report.notes
    assert doctor._("doctor_note_provider_unresolved") not in report.notes


def test_strict_ne_bloque_pas_quand_aucun_provider_ne_peut_tourner(
    tmp_path: Path, poste_sans_virtualisation: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Mesuré le 2026-12-01 dans une VM sans virtualisation imbriquée, sur le
    catalogue kubernetes (kvm, incus) : `--strict` sortait en 9 en réclamant
    Terraform, les collections et un choix de provider impossible, alors que
    les labs shell du catalogue étaient jouables. Rien de vm n'est requis."""
    monkeypatch.setattr(doctor, "_check_terraform", lambda: doctor._check("terraform", False, "absent"))
    monkeypatch.setattr(doctor, "_check_ansible", lambda: doctor._check("ansible", False, "absent"))

    report = doctor.collect_checks(tmp_path, _catalogue_vm(["kvm", "incus"]))

    requis = {c.key for c in report.required}
    assert not requis & {"terraform", "ansible", "collections", "egress", "provider", "hw_virt"}
    assert not {c.key for c in report.failing()} & {"terraform", "ansible", "provider", "hw_virt"}


def test_un_provider_fixe_garde_son_echec_requis(
    tmp_path: Path, poste_sans_virtualisation: None
) -> None:
    """Un provider choisi (catalogue ou `use --provider`) n'est pas une absence
    de provider : son échec reste requis, et `--strict` le dit."""
    meta = RepoMetadata(
        id="demo", category="demo",
        infra=InfraDefinition(provider="kvm", providers_available=["kvm", "incus"]),
    )

    report = doctor.collect_checks(tmp_path, meta)

    assert "hw_virt" in {c.key for c in report.failing()}
    assert not report.a_savoir or "provider" not in {c.key for c in report.a_savoir}


def test_fix_ne_lance_rien_quand_aucun_provider_ne_convient(
    tmp_path: Path, poste_sans_virtualisation: None
) -> None:
    """Ni choix de provider, ni virtualisation au plan : aucune commande ne les
    corrige sur ce poste. Ils sont signalés comme non traités (« À savoir »)."""
    from dsoxlab.services.remediation import planifier

    report = doctor.collect_checks(tmp_path, _catalogue_vm(["kvm", "incus"]))
    plan = planifier(report, actions={"provider": lambda: None})

    toutes = {e.cle for e in [*plan.sans_sudo, *plan.root, *plan.manuelles]}
    assert not toutes & {"provider", "hw_virt", "terraform", "ansible", "collections"}


def test_un_provider_distant_declare_reste_la_voie_proposee(
    tmp_path: Path, poste_sans_virtualisation: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(doctor, "providers_packages", lambda: ("incus", "kvm", "nuage"))
    report = doctor.collect_checks(tmp_path, _catalogue_vm(["kvm", "incus", "nuage"]))
    provider = next(c for c in report.required if c.key == "provider")

    assert provider.hint == "dsoxlab use --provider nuage"
    assert report.provider == "nuage"
    assert doctor._("doctor_note_aucun_provider_compatible") not in report.notes


# ── le plan de --fix suit le diagnostic : pas de KVM sans /dev/kvm ─────────


@pytest.fixture
def sondes_avec_remedes(monkeypatch: pytest.MonkeyPatch) -> None:
    """Des sondes virsh et incus rouges, avec le remède qu'elles portent en vrai.

    Sans remède, le contrôle kvm n'entrerait jamais dans le plan, et le test ne
    verrait pas le défaut : c'est par son remède (« Installer libvirt et
    QEMU ») que le socle KVM y entrait.
    """
    from dsoxlab.services.doctor_controles.remedes import remede, systeme

    sys_ = systeme()
    monkeypatch.setattr(doctor, "_hypervisor_checks", lambda: {
        "kvm": doctor._check("kvm", False, "virsh not found", remede=remede("kvm", sys_)),
        "incus": doctor._check("incus", False, "not found", remede=remede("incus", sys_)),
    })


@pytest.mark.parametrize("candidats", [["kvm", "incus", "nuage"], ["kvm", "incus"]])
def test_le_fix_n_installe_pas_kvm_sans_dev_kvm(
    tmp_path: Path, poste_sans_virtualisation: None, sondes_avec_remedes: None,
    candidats: list[str],
) -> None:
    """Mesuré le 2026-12-01 dans une VM Incus sans vmx (dsoxlab 0.11.3, catalogue
    linux) : le diagnostic listait 4 étapes sans KVM, et le plan de --fix en
    ajoutait une cinquième, « Install libvirt and QEMU », avec les composants
    git, kvm, efi, groupes et pool."""
    from dsoxlab.services.remediation import planifier, variables_du_poste

    report = doctor.collect_checks(tmp_path, _catalogue_vm(candidats))
    plan = planifier(report, actions={"provider": lambda: None})

    assert not report.kvm_possible
    etapes = {e.cle for e in [*plan.sans_sudo, *plan.root, *plan.manuelles]}
    assert not etapes & {"kvm", "groupes", "libvirt_pool", "efi"}
    composants = variables_du_poste(
        plan.root, "student", "socle", kvm_possible=report.kvm_possible,
    )["composants"] if plan.root else []
    assert not set(composants) & {"kvm", "efi", "groupes", "pool"}


def test_avec_dev_kvm_le_socle_kvm_reste_au_plan(
    tmp_path: Path, poste_linux: Path, sondes_avec_remedes: None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Le contre-témoin : un poste qui PEUT faire tourner KVM garde le profil
    socle de --fix, même quand le catalogue recommande un provider distant."""
    from dsoxlab.services.remediation import planifier, variables_du_poste

    monkeypatch.setattr(doctor, "get_all_labs", lambda root: [_lab_vm()])
    monkeypatch.setattr(doctor, "providers_packages", lambda: ("incus", "kvm", "nuage"))
    report = doctor.collect_checks(tmp_path, _catalogue_vm(["nuage"]))
    plan = planifier(report)

    assert report.kvm_possible
    assert "kvm" in {e.cle for e in plan.root}
    composants = variables_du_poste(plan.root, "student", "socle", kvm_possible=True)["composants"]
    assert {"kvm", "efi", "groupes", "pool"} <= set(composants)
