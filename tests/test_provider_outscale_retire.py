"""Outscale n'est plus un provider de dsoxlab (décision du 2026-12-19).

Le modèle Terraform outscale était packagé sans être vraiment pris en charge :
aucun catalogue ne l'éprouvait, et son état restait « en cours » dans
``templates/terraform/README.md``. dsoxlab garde deux providers, kvm et incus.
Outscale reste un sujet de formation (le catalogue cloud l'enseigne avec un
émulateur), il n'est plus une façon de monter les machines d'un catalogue.

Ces tests tiennent la décision dans les deux sens : le modèle et son lecteur
d'identifiants ont disparu, et un catalogue qui cite encore ``outscale`` reçoit
un refus qui nomme les providers disponibles, au lieu d'une recommandation que
``provision`` ne pourrait pas tenir.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from dsoxlab.infra import credentials
from dsoxlab.models import InfraDefinition, RepoMetadata
from dsoxlab.models.lab import (
    LabDefinition,
    RuntimeConfig,
    RuntimeType,
    Target,
    ValidationConfig,
)
from dsoxlab.services import doctor
from dsoxlab.templates import providers_packages, template_root, terraform_template


def test_seuls_kvm_et_incus_sont_packages() -> None:
    assert providers_packages() == ("incus", "kvm")


def test_un_modele_retire_n_a_plus_de_main_tf_suivi() -> None:
    """Un ``.terraform/`` resté sur un poste après un ``terraform init`` ne
    compte pas : seul un ``main.tf`` fait un provider."""
    assert not (template_root() / "terraform" / "outscale" / "main.tf").exists()


def test_un_provider_outscale_est_refuse_en_nommant_les_disponibles() -> None:
    with pytest.raises(FileNotFoundError) as refus:
        terraform_template("outscale")
    assert "incus" in str(refus.value)
    assert "kvm" in str(refus.value)


def test_plus_de_lecteur_d_identifiants_outscale() -> None:
    with pytest.raises(NotImplementedError):
        credentials.load("outscale")


# ── doctor ne propose pas ce que provision ne saurait pas monter ───────────


def _sondes() -> dict[str, doctor.Check]:
    return {
        "kvm": doctor._check("kvm", False, "sonde"),
        "incus": doctor._check("incus", False, "sonde"),
    }


def _catalogue(candidats: list[str]) -> RepoMetadata:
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
def poste_sans_virtualisation(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(doctor, "_KVM_DEVICE", tmp_path / "absent")
    monkeypatch.setattr(doctor.platform, "system", lambda: "Linux")
    monkeypatch.setattr(doctor.platform, "machine", lambda: "x86_64")
    monkeypatch.setattr(doctor, "_hypervisor_checks", _sondes)
    monkeypatch.setattr(doctor, "get_all_labs", lambda root: [_lab_vm()])


def test_un_candidat_sans_modele_n_est_jamais_recommande(
    poste_sans_virtualisation: None,
) -> None:
    """Avant, ``outscale`` était proposé dès que le poste n'avait pas de
    virtualisation : ``provision`` aurait ensuite échoué faute de modèle."""
    assert doctor.provider_recommande(["kvm", "incus", "outscale"], _sondes()) == ""
    assert doctor.provider_recommande(["outscale"], _sondes()) == ""


def test_un_provider_actif_sans_modele_est_un_controle_rouge(
    tmp_path: Path, poste_sans_virtualisation: None,
) -> None:
    """Choisi par ``DSOXLAB_PROVIDER`` ou ``use --provider`` (la lecture du
    ``meta.yml`` le résout dans ``infra.provider``), un provider que dsoxlab ne
    sait pas monter ne passe plus pour un cloud qui marche."""
    catalogue = RepoMetadata(
        id="demo", category="demo",
        infra=InfraDefinition(provider="outscale", providers_available=["kvm", "outscale"]),
    )
    report = doctor.collect_checks(tmp_path, catalogue)
    provider = next(c for c in report.required if c.key == "provider")

    assert not provider.ok
    assert "kvm" in provider.detail and "incus" in provider.detail
    assert doctor._("doctor_note_remote_provider", provider="outscale") not in report.notes
