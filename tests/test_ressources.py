"""Les ressources du poste, telles que la fenêtre Ressources les montre (issue #443).

Les sondes (virsh, incus, docker) sont simulées : le test ne dépend ni de la
machine qui le joue, ni de ce qui y tourne. Ce qui est vérifié :

- une ressource n'est retenue que si elle est à dsoxlab (index de provenance,
  métadonnées, préfixe ``dsoxlab-``) ;
- l'état et la mémoire sont lus, et une machine arrêtée n'occupe rien ;
- une sonde absente se dit « absente », une sonde en échec « non mesurée » :
  jamais une liste vide qui ferait croire qu'il n'y a rien ;
- le pont du dashboard rend l'inventaire et son document Markdown.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path

import pytest

from dsoxlab.services import provenance, ressources, workspace
from dsoxlab.utils.shell import CommandResult

Reponses = dict[tuple[str, ...], CommandResult]


def _ok(stdout: str) -> CommandResult:
    return CommandResult(0, stdout, "")


ABSENT = CommandResult(127, "", "", failure="not_found")
ECHEC = CommandResult(1, "", "error: failed to connect to the hypervisor\n")


def _faux_run(reponses: Reponses) -> Callable[..., CommandResult]:
    def run(cmd: list[str], **_kw: object) -> CommandResult:
        for prefixe, resultat in reponses.items():
            if tuple(cmd[: len(prefixe)]) == prefixe:
                return resultat
        return ABSENT
    return run


@pytest.fixture(autouse=True)
def _isoler(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.setattr(provenance, "lire_sur_la_ressource", lambda *_a, **_k: None)
    monkeypatch.setattr(ressources, "memoire_du_poste", lambda: (16 * 1024**3, 8 * 1024**3))


def _origine(nom: str, catalogue: str, provider: str = "kvm") -> provenance.Origine:
    return provenance.Origine(catalog_id=catalogue, catalog_path="/x", provider=provider,
                              resource=nom, provisioned_at="", provision_id="")


VIRSH = ("virsh", "-c", ressources.URI_LIBVIRT)


def test_seules_les_machines_de_dsoxlab_sont_retenues(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(provenance, "toutes_les_origines",
                        lambda: [_origine("alma-1.lab", "linux"), _origine("old.lab", "dns")])
    monkeypatch.setattr(ressources, "run_command", _faux_run({
        (*VIRSH, "list"): _ok("alma-1.lab\nperso-vm\nold.lab\n"),
        (*VIRSH, "dominfo", "alma-1.lab"): _ok("State:          running\nMax memory:     2097152 KiB\n"),
        (*VIRSH, "dominfo", "old.lab"): _ok("State:          shut off\nMax memory:     786432 KiB\n"),
        (*VIRSH, "dommemstat", "alma-1.lab"): _ok("actual 2097152\nrss 944008\n"),
    }))

    source = ressources._kvm()

    assert source.etat == ressources.MESURE
    noms = {r.nom: r for r in source.ressources}
    assert set(noms) == {"alma-1.lab", "old.lab"}, "perso-vm n'est pas à dsoxlab"
    alma, ancienne = noms["alma-1.lab"], noms["old.lab"]
    assert (alma.catalogue, alma.etat) == ("linux", ressources.EN_COURS)
    assert alma.memoire_allouee == 2 * 1024**3
    assert alma.memoire_occupee == 944008 * 1024
    assert (ancienne.etat, ancienne.memoire_occupee) == (ressources.ARRETE, 0)


def test_une_machine_en_pause_est_dite_en_pause(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(provenance, "toutes_les_origines", lambda: [_origine("a.lab", "c")])
    monkeypatch.setattr(ressources, "run_command", _faux_run({
        (*VIRSH, "list"): _ok("a.lab\n"),
        (*VIRSH, "dominfo"): _ok("State:          paused\nMax memory:     1048576 KiB\n"),
        (*VIRSH, "dommemstat"): _ok("rss 1024\n"),
    }))

    (machine,) = ressources._kvm().ressources

    assert machine.etat == ressources.EN_PAUSE
    assert machine.memoire_occupee == 1024 * 1024


def test_un_outil_absent_n_est_pas_une_liste_vide(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ressources, "run_command", _faux_run({}))

    inventaire = ressources.inventorier()

    assert {s.type: s.etat for s in inventaire.sources} == {
        "kvm": ressources.ABSENT, "incus": ressources.ABSENT, "docker": ressources.ABSENT}


def test_une_sonde_en_echec_se_dit_non_mesuree(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(provenance, "toutes_les_origines", list)
    monkeypatch.setattr(ressources, "run_command", _faux_run({
        (*VIRSH, "list"): ECHEC,
        ("incus", "list"): _ok("[]"),
        ("docker", "ps"): ECHEC,
    }))

    sources = {s.type: s for s in ressources.inventorier().sources}

    assert sources["kvm"].etat == ressources.NON_MESURE
    assert "hypervisor" in sources["kvm"].detail
    assert sources["incus"].etat == ressources.MESURE and not sources["incus"].ressources
    assert sources["docker"].etat == ressources.NON_MESURE
    # Les deux sources en échec le disent dans le document, avec leur raison.
    document = ressources.en_markdown(ressources.inventorier())
    assert document.count("hypervisor") == 2


def test_incus_retient_les_instances_marquees(monkeypatch: pytest.MonkeyPatch) -> None:
    instances = [
        {"name": "web-1", "status": "Running", "type": "virtual-machine",
         "config": {"user.dsoxlab.catalog_id": "k8s", "limits.memory": "2GiB"},
         "state": {"memory": {"usage": 600 * 1024**2}}},
        {"name": "perso", "status": "Running", "type": "container", "config": {}, "state": {}},
        {"name": "gel", "status": "Frozen", "type": "container",
         "config": {"user.dsoxlab.catalog_id": "k8s"}, "state": {"memory": {"usage": 10}}},
    ]
    monkeypatch.setattr(provenance, "toutes_les_origines", list)
    monkeypatch.setattr(ressources, "run_command", _faux_run({
        ("incus", "list"): _ok(json.dumps(instances))}))

    noms = {r.nom: r for r in ressources._incus().ressources}

    assert set(noms) == {"web-1", "gel"}
    assert noms["web-1"].memoire_allouee == 2 * 1024**3
    assert noms["web-1"].memoire_occupee == 600 * 1024**2
    assert noms["gel"].etat == ressources.EN_PAUSE


def test_un_conteneur_est_rattache_au_depot_le_plus_long() -> None:
    depots = ["linux", "linux-dsoxlab-training"]

    assert ressources.catalogue_d_un_conteneur("dsoxlab-linux-dsoxlab-training-db", depots) \
        == "linux-dsoxlab-training"
    assert ressources.catalogue_d_un_conteneur("dsoxlab-autre-db", depots) is None


def test_docker_lit_etat_et_memoire(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    (tmp_path / "state" / "dsoxlab" / "terraform-training").mkdir(parents=True)
    lignes = "\n".join(json.dumps(c) for c in (
        {"Names": "dsoxlab-terraform-training-vault", "State": "running"},
        {"Names": "dsoxlab-terraform-training-db", "State": "exited"},
    ))
    monkeypatch.setattr(ressources, "run_command", _faux_run({
        ("docker", "ps"): _ok(lignes + "\n"),
        ("docker", "stats"): _ok(json.dumps(
            {"Name": "dsoxlab-terraform-training-vault", "MemUsage": "168.7MiB / 46.83GiB"}) + "\n"),
    }))

    noms = {r.nom: r for r in ressources._docker().ressources}

    assert noms["dsoxlab-terraform-training-vault"].catalogue == "terraform-training"
    assert noms["dsoxlab-terraform-training-vault"].memoire_occupee == int(168.7 * 1024**2)
    assert (noms["dsoxlab-terraform-training-db"].etat,
            noms["dsoxlab-terraform-training-db"].memoire_occupee) == (ressources.ARRETE, 0)


@pytest.mark.parametrize(("texte", "octets"), [
    ("2GiB", 2 * 1024**3), ("1536MiB", 1536 * 1024**2), ("2097152 KiB", 2 * 1024**3),
    ("1GB", 10**9), ("n'importe quoi", None), ("", None),
])
def test_taille_en_octets(texte: str, octets: int | None) -> None:
    assert ressources.taille_en_octets(texte) == octets


def test_la_memoire_est_totalisee_par_catalogue() -> None:
    inventaire = ressources.Inventaire([
        ressources.Source("kvm", ressources.MESURE, ressources=[
            ressources.Ressource("a", "kvm", "linux", ressources.EN_COURS, None, 300),
            ressources.Ressource("b", "kvm", "linux", ressources.EN_COURS, None, 200),
            ressources.Ressource("c", "kvm", "dns", ressources.EN_COURS, None, None),
        ])], 1000, 500)

    assert inventaire.occupee_par_dsoxlab() == 500
    assert inventaire.par_catalogue() == {"linux": 500, "dns": 0}


def test_le_pont_du_dashboard_rend_le_document(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ressources, "run_command", _faux_run({}))

    reponse = workspace._bridge_answers(["resources"])

    assert reponse is not None and reponse["schema"] == ressources.SCHEMA
    assert {s["status"] for s in reponse["sources"]} == {ressources.ABSENT}
    assert isinstance(reponse["markdown"], str) and reponse["markdown"].startswith(
        ressources.en_markdown(ressources.inventorier()).splitlines()[0])
    assert workspace._bridge_answers(["resources", "en trop"]) is None
