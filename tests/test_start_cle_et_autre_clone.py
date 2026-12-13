"""``start`` et ``run`` face à la clé SSH du catalogue (#485) et à un autre clone (#486).

#485. Sur un catalogue posé par ``catalog add``, ``start`` d'un lab ``vm``
s'arrêtait sur « il manque : Clé SSH du catalogue » et proposait
``dsoxlab doctor``. Ce contrôle ne répare rien. Lancé depuis ``~``, il ne voit
même aucun catalogue et conclut « Tout est prêt ». La clé est une action interne,
sans privilège : ``start`` la crée. Pour un autre prérequis, il affiche le remède
et une commande de reprise qui vise le bon catalogue.

#486. Deux clones du même catalogue partagent le même state. ``start`` lancé
depuis le second trouvait la machine montée par le premier, la réutilisait, et
Ansible échouait en ``Permission denied``, parce que la clé posée sur la machine
est celle de l'autre clone. La provenance (#345) savait d'où venait la machine :
``run`` s'arrête désormais avant le playbook, en nommant ce dossier.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from dsoxlab.cli import app
from dsoxlab.models.repo import InfraDefinition, RepoMetadata
from dsoxlab.services import provenance as prov

runner = CliRunner()

_META = """\
repo:
  id: deux-clones
  category: domaine

infra:
  provider: kvm
  network: reseau
  cidr: 10.10.10.0/24
  hosts:
    - name: un.lab
      distro: alma10
"""

_LAB_VM = """\
id: lab-vm
title: Lab vm
level: l1
skills: [demo]
distros: [alma10]
doc_url: https://example.test/docs/vm/
runtime:
  type: vm
  targets:
    - name: alma
      host: un.lab
  default: alma
"""


def _poser_un_clone(racine: Path, cle: str | None) -> Path:
    (racine / "meta.yml").parent.mkdir(parents=True, exist_ok=True)
    (racine / "meta.yml").write_text(_META, encoding="utf-8")
    dossier = racine / "labs" / "domaine" / "lab-vm"
    (dossier / "challenge" / "tests").mkdir(parents=True)
    (dossier / "lab.yaml").write_text(_LAB_VM, encoding="utf-8")
    if cle is not None:
        _poser_la_cle(racine, cle)
    return racine


def _poser_la_cle(racine: Path, cle: str) -> None:
    (racine / "ssh").mkdir(parents=True, exist_ok=True)
    (racine / "ssh" / "id_ed25519").write_text("privee\n", encoding="utf-8")
    (racine / "ssh" / "id_ed25519.pub").write_text(
        f"ssh-ed25519 {cle} dsoxlab-lab\n", encoding="utf-8",
    )


@pytest.fixture
def environnement(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "etat"))
    monkeypatch.setenv("HOME", str(tmp_path / "maison"))
    monkeypatch.setenv("DSOXLAB_LANG", "en")
    monkeypatch.delenv("LAB_HOME", raising=False)
    monkeypatch.delenv("DSOXLAB_PROVIDER", raising=False)
    (tmp_path / "ailleurs").mkdir()
    monkeypatch.chdir(tmp_path / "ailleurs")
    return tmp_path


@pytest.fixture
def run_simule(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, Any]]:
    import dsoxlab.cli.parcours as parcours_cli

    appels: list[dict[str, Any]] = []
    monkeypatch.setattr(parcours_cli, "run", lambda **kw: appels.append(kw))
    return appels


# ── #485 : la clé SSH du catalogue ───────────────────────────────────────────


def test_start_cree_la_cle_ssh_qui_manque_et_continue(
    environnement: Path, monkeypatch: pytest.MonkeyPatch,
    run_simule: list[dict[str, Any]],
) -> None:
    """Le cas vécu : un clone de ``catalog add``, sans ``ssh/``."""
    from dsoxlab.cli import demarrage
    from dsoxlab.services import doctor
    from dsoxlab.services.doctor_controles import catalogue as controles

    racine = _poser_un_clone(environnement / "clone", cle=None)

    def _diagnostic(root: Path, _meta: Any, hosts: Any = None, lab: Any = None) -> Any:
        # Le vrai contrôle de la clé, seul : le reste du poste n'est pas le sujet.
        return doctor.DoctorReport(required=[controles._check_cle_ssh(root)])

    monkeypatch.setattr(doctor, "collect_checks", _diagnostic)
    monkeypatch.setattr(
        controles, "creer_cle_ssh",
        lambda root: _poser_la_cle(root, "AAAAneuve") or None,
    )
    monkeypatch.setattr(demarrage, "_hotes_a_monter", lambda _root, _hotes=None: [])

    resultat = runner.invoke(app, ["start", "lab-vm", "--lab-home", str(racine)])

    assert resultat.exit_code == 0, resultat.output
    assert (racine / "ssh" / "id_ed25519.pub").is_file()
    assert "id_ed25519.pub" in resultat.output.replace("\n", "")
    assert run_simule, "start s'est arrêté au lieu de dérouler le lab"


def test_un_prerequis_manquant_affiche_son_remede_et_vise_le_catalogue(
    environnement: Path, monkeypatch: pytest.MonkeyPatch,
    run_simule: list[dict[str, Any]],
) -> None:
    """``dsoxlab doctor`` seul, lancé d'ailleurs, ne regardait pas ce catalogue."""
    from dsoxlab.services import doctor
    from dsoxlab.services.doctor_controles.remedes import Remede

    racine = _poser_un_clone(environnement / "clone", cle="AAAAici")
    monkeypatch.setattr(
        doctor, "collect_checks",
        lambda _root, _meta, hosts=None, lab=None: doctor.DoctorReport(
            required=[doctor._check(
                "terraform", False, "introuvable",
                remede=Remede("terraform", ("sudo apt install terraform",), root=True),
            )],
        ),
    )

    resultat = runner.invoke(app, ["start", "lab-vm", "--lab-home", str(racine)])

    assert resultat.exit_code == 2, resultat.output
    assert "sudo apt install terraform" in resultat.output
    sortie = resultat.output.replace("\n", "")
    assert f"dsoxlab doctor --fix --lab-home {racine}" in sortie
    assert run_simule == []


# ── #486 : une machine montée par un autre clone ─────────────────────────────


def _meta(racine: Path) -> RepoMetadata:
    return RepoMetadata(
        id="deux-clones", path=racine,
        infra=InfraDefinition(provider="kvm", network="reseau", cidr="10.10.10.0/24"),
    )


def _consigner(depuis: Path) -> None:
    prov.enregistrer(prov.construire(
        _meta(depuis), provider="kvm", ressources=["un.lab"],
        provision_id="p1", horodate="2026-12-11T14:57:35Z",
    ), "deux-clones")


class TestMachinesDUnAutreClone:
    def test_une_machine_montee_par_un_clone_a_la_cle_differente_est_rendue(
        self, environnement: Path,
    ) -> None:
        premier = _poser_un_clone(environnement / "premier", cle="AAAApremier")
        second = _poser_un_clone(environnement / "second", cle="AAAAsecond")
        _consigner(premier)

        etrangeres = prov.machines_d_un_autre_clone(_meta(second), ["un.lab"])

        assert [o.catalog_path for o in etrangeres] == [str(premier.resolve())]

    def test_la_meme_cle_ne_bloque_rien(self, environnement: Path) -> None:
        premier = _poser_un_clone(environnement / "premier", cle="AAAAcommune")
        second = _poser_un_clone(environnement / "second", cle="AAAAcommune")
        _consigner(premier)

        assert prov.machines_d_un_autre_clone(_meta(second), ["un.lab"]) == []

    def test_un_clone_d_origine_disparu_ne_bloque_rien(self, environnement: Path) -> None:
        """Un clone déplacé a emporté sa clé : on ne sait pas, donc on ne refuse pas."""
        premier = environnement / "premier-disparu"
        second = _poser_un_clone(environnement / "second", cle="AAAAsecond")
        premier.mkdir()
        _consigner(premier)
        premier.rmdir()

        assert prov.machines_d_un_autre_clone(_meta(second), ["un.lab"]) == []

    def test_une_machine_montee_ici_ne_bloque_rien(self, environnement: Path) -> None:
        ici = _poser_un_clone(environnement / "ici", cle="AAAAici")
        _consigner(ici)

        assert prov.machines_d_un_autre_clone(_meta(ici), ["un.lab"]) == []

    def test_une_machine_hors_du_lab_n_est_pas_regardee(self, environnement: Path) -> None:
        premier = _poser_un_clone(environnement / "premier", cle="AAAApremier")
        second = _poser_un_clone(environnement / "second", cle="AAAAsecond")
        _consigner(premier)

        assert prov.machines_d_un_autre_clone(_meta(second), ["autre.lab"]) == []


def test_run_refuse_une_machine_d_un_autre_clone_avant_le_playbook(
    environnement: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    import dsoxlab.cli.parcours as parcours_cli

    premier = _poser_un_clone(environnement / "premier", cle="AAAApremier")
    second = _poser_un_clone(environnement / "second", cle="AAAAsecond")
    _consigner(premier)
    joues: list[str] = []
    monkeypatch.setattr(
        parcours_cli, "run_lab", lambda lab, **kw: joues.append(lab.id),
    )

    resultat = runner.invoke(app, ["run", "lab-vm", "--lab-home", str(second)])

    assert resultat.exit_code == 2, resultat.output
    sortie = resultat.output.replace("\n", "")
    assert str(premier.resolve()) in sortie
    assert "un.lab" in sortie
    assert joues == [], "le playbook est parti vers une machine qui refusera la clé"
