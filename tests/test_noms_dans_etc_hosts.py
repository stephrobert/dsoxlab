"""Les noms des machines se résolvent pour tous les outils du poste (issue #535).

Le fragment ``~/.ssh/config.d/<repo-id>.conf`` ne sert que ``ssh`` : sur un
poste équipé par dsoxlab seul, ``curl -I http://web1.lab`` répondait « Could not
resolve host » pendant que ``ssh web1.lab`` marchait. dsoxlab tient donc un bloc
balisé dans ``/etc/hosts``, écrit au ``provision`` et retiré au ``destroy``,
avec le même cycle de vie que le fragment SSH.

Aucun de ces tests ne touche le vrai ``/etc/hosts`` : ``tests/conftest.py``
redirige ``FICHIER_HOSTS`` vers un fichier jetable pour toute la suite.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from dsoxlab.cli import app, destruction, infrastructure
from dsoxlab.infra import inventory, noms_hotes, terraform
from dsoxlab.models.repo import RepoMetadata

runner = CliRunner()

AVANT = "127.0.0.1 localhost\n::1 localhost ip6-localhost\n"


def _inventaire(hotes: dict[str, str]) -> dict[str, Any]:
    return {"all": {"children": {"labenv": {"hosts": {
        nom: {"ansible_host": ip, "ansible_user": "ansible"} for nom, ip in hotes.items()
    }}}}}


# ── Le contenu du fichier ──────────────────────────────────────────────────


def test_le_bloc_s_ajoute_a_la_fin_sans_toucher_au_reste() -> None:
    nouveau = noms_hotes.contenu_hosts(
        AVANT, "ansible", [("10.10.20.12", "web1.lab"), ("10.10.20.14", "db1.lab")]
    )
    assert nouveau.startswith(AVANT)
    assert nouveau.endswith(
        "# BEGIN dsoxlab ansible\n"
        "10.10.20.12 web1.lab\n"
        "10.10.20.14 db1.lab\n"
        "# END dsoxlab ansible\n"
    )


def test_un_fichier_sans_saut_de_ligne_final_n_est_pas_colle_au_bloc() -> None:
    nouveau = noms_hotes.contenu_hosts("127.0.0.1 localhost", "a", [("10.0.0.1", "x.lab")])
    assert nouveau.splitlines()[:2] == ["127.0.0.1 localhost", "# BEGIN dsoxlab a"]


def test_un_second_passage_remplace_le_bloc_au_lieu_de_l_empiler() -> None:
    premier = noms_hotes.contenu_hosts(AVANT, "ansible", [("10.10.20.12", "web1.lab")])
    second = noms_hotes.contenu_hosts(premier, "ansible", [("10.10.20.99", "web1.lab")])
    assert second.count("# BEGIN dsoxlab ansible") == 1
    assert "10.10.20.12" not in second
    assert "10.10.20.99 web1.lab" in second


def test_une_liste_vide_retire_le_bloc_et_rend_le_fichier_d_origine() -> None:
    avec = noms_hotes.contenu_hosts(AVANT, "ansible", [("10.10.20.12", "web1.lab")])
    assert noms_hotes.contenu_hosts(avec, "ansible", []) == AVANT


def test_deux_catalogues_gardent_chacun_leur_bloc() -> None:
    deux = noms_hotes.contenu_hosts(
        noms_hotes.contenu_hosts(AVANT, "ansible", [("10.10.20.12", "web1.lab")]),
        "linux", [("10.10.10.11", "alma.lab")],
    )
    sans_ansible = noms_hotes.contenu_hosts(deux, "ansible", [])
    assert "web1.lab" not in sans_ansible
    assert "10.10.10.11 alma.lab" in sans_ansible


def test_un_catalogue_dont_l_id_prolonge_un_autre_ne_lui_vole_pas_son_bloc() -> None:
    deux = noms_hotes.contenu_hosts(
        noms_hotes.contenu_hosts(AVANT, "ansible", [("10.0.0.1", "a.lab")]),
        "ansible-training", [("10.0.0.2", "b.lab")],
    )
    assert "10.0.0.2 b.lab" in noms_hotes.contenu_hosts(deux, "ansible", [])


def test_les_entrees_viennent_de_l_inventaire_et_ignorent_un_hote_sans_adresse() -> None:
    inv = _inventaire({"web1.lab": "10.10.20.12", "db1.lab": "10.10.20.14", "x.lab": ""})
    assert noms_hotes.entrees_depuis_inventaire(inv) == [
        ("10.10.20.14", "db1.lab"), ("10.10.20.12", "web1.lab"),
    ]


def test_une_ligne_hors_du_bloc_qui_donne_une_autre_adresse_est_signalee() -> None:
    """La première ligne qui nomme un hôte l'emporte : l'ancienne masquerait la nôtre."""
    actuel = (
        AVANT
        + "# BEGIN ansible-training lab-hosts\n"
        + "10.10.20.12 web1.lab\n"
        + "10.10.20.50 db1.lab  # ancienne adresse\n"
        + "# END ansible-training lab-hosts\n"
    )
    entrees = [("10.10.20.12", "web1.lab"), ("10.10.20.14", "db1.lab")]
    assert noms_hotes.noms_en_conflit(actuel, "ansible", entrees) == ["db1.lab"]


def test_notre_propre_bloc_n_est_jamais_un_conflit() -> None:
    avec = noms_hotes.contenu_hosts(AVANT, "ansible", [("10.10.20.12", "web1.lab")])
    assert noms_hotes.noms_en_conflit(avec, "ansible", [("10.10.20.99", "web1.lab")]) == []


# ── L'écriture du fichier ──────────────────────────────────────────────────


@pytest.fixture
def meta(tmp_path: Path) -> RepoMetadata:
    chemin = tmp_path / "meta-seul.yml"
    chemin.write_text("repo:\n  id: ansible\n  category: demo\n", encoding="utf-8")
    return RepoMetadata.from_yaml(chemin)


def test_un_fichier_inscriptible_est_ecrit_directement(meta: RepoMetadata) -> None:
    noms_hotes.FICHIER_HOSTS.write_text(AVANT, encoding="utf-8")
    resultat = noms_hotes.ecrire_noms(_inventaire({"web1.lab": "10.10.20.12"}), meta)
    assert resultat.modifie and resultat.erreur is None
    assert "10.10.20.12 web1.lab" in noms_hotes.FICHIER_HOSTS.read_text(encoding="utf-8")


def test_rien_n_est_reecrit_quand_le_bloc_est_deja_juste(
    meta: RepoMetadata, monkeypatch: pytest.MonkeyPatch
) -> None:
    noms_hotes.FICHIER_HOSTS.write_text(AVANT, encoding="utf-8")
    noms_hotes.ecrire_noms(_inventaire({"web1.lab": "10.10.20.12"}), meta)
    monkeypatch.setattr(noms_hotes, "_remplacer", _interdit)
    resultat = noms_hotes.ecrire_noms(_inventaire({"web1.lab": "10.10.20.12"}), meta)
    assert not resultat.modifie and resultat.erreur is None


def _interdit(*args: object, **kwargs: object) -> None:
    raise AssertionError("aucune écriture n'était attendue")


def test_un_fichier_protege_passe_par_sudo_sans_mot_de_passe_hors_terminal(
    meta: RepoMetadata, monkeypatch: pytest.MonkeyPatch
) -> None:
    noms_hotes.FICHIER_HOSTS.write_text(AVANT, encoding="utf-8")
    noms_hotes.FICHIER_HOSTS.chmod(0o444)
    appels: list[tuple[list[str], str]] = []

    def faux_sudo(cmd: list[str], contenu: str) -> str | None:
        appels.append((cmd, contenu))
        return None

    monkeypatch.setattr(noms_hotes, "_par_sudo", faux_sudo)
    resultat = noms_hotes.ecrire_noms(
        _inventaire({"web1.lab": "10.10.20.12"}), meta, interactif=False
    )
    assert resultat.modifie and resultat.erreur is None
    assert appels and appels[0][0] == ["sudo", "-n", "tee", str(noms_hotes.FICHIER_HOSTS)]
    assert "10.10.20.12 web1.lab" in appels[0][1]


def test_dans_un_terminal_sudo_peut_demander_le_mot_de_passe(
    meta: RepoMetadata, monkeypatch: pytest.MonkeyPatch
) -> None:
    noms_hotes.FICHIER_HOSTS.write_text(AVANT, encoding="utf-8")
    noms_hotes.FICHIER_HOSTS.chmod(0o444)
    appels: list[list[str]] = []
    monkeypatch.setattr(noms_hotes, "_par_sudo", lambda cmd, contenu: appels.append(cmd))
    noms_hotes.ecrire_noms(_inventaire({"web1.lab": "10.10.20.12"}), meta, interactif=True)
    assert appels == [["sudo", "tee", str(noms_hotes.FICHIER_HOSTS)]]


def test_un_refus_de_sudo_est_rendu_et_le_fichier_reste_intact(
    meta: RepoMetadata, monkeypatch: pytest.MonkeyPatch
) -> None:
    noms_hotes.FICHIER_HOSTS.write_text(AVANT, encoding="utf-8")
    noms_hotes.FICHIER_HOSTS.chmod(0o444)
    monkeypatch.setattr(
        noms_hotes, "_par_sudo", lambda cmd, contenu: "sudo: a password is required"
    )
    resultat = noms_hotes.ecrire_noms(_inventaire({"web1.lab": "10.10.20.12"}), meta)
    assert not resultat.modifie
    assert resultat.erreur == "sudo: a password is required"
    assert noms_hotes.FICHIER_HOSTS.read_text(encoding="utf-8") == AVANT


def test_retirer_sans_bloc_ne_touche_a_rien(
    meta: RepoMetadata, monkeypatch: pytest.MonkeyPatch
) -> None:
    noms_hotes.FICHIER_HOSTS.write_text(AVANT, encoding="utf-8")
    monkeypatch.setattr(noms_hotes, "_remplacer", _interdit)
    resultat = noms_hotes.retirer_noms(meta)
    assert not resultat.modifie and resultat.erreur is None


# ── Le parcours : provision écrit, destroy retire ──────────────────────────


@pytest.fixture
def depot(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    monkeypatch.setenv("DSOXLAB_NO_UPDATE_CHECK", "1")
    monkeypatch.setenv("DSOXLAB_LANG", "en")
    monkeypatch.delenv("DSOXLAB_PROVIDER", raising=False)
    repo = tmp_path / "repo"
    (repo / "ssh").mkdir(parents=True)
    (repo / "ssh" / "id_ed25519.pub").write_text("ssh-ed25519 AAAA test\n", encoding="utf-8")
    (repo / "labs").mkdir()
    (repo / "meta.yml").write_text(
        "repo:\n  id: ansible\n  category: demo\n"
        "infra:\n  provider: kvm\n  network: lab-a\n  cidr: 10.10.20.0/24\n"
        "  hosts:\n    - name: web1.lab\n    - name: db1.lab\n",
        encoding="utf-8",
    )
    noms_hotes.FICHIER_HOSTS.write_text(AVANT, encoding="utf-8")
    return repo


def test_le_provision_ecrit_les_noms_dans_etc_hosts(
    depot: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        inventory, "read_terraform_outputs",
        lambda meta: {"hosts": {"web1.lab": "10.10.20.12", "db1.lab": "10.10.20.14"}},
    )
    meta = RepoMetadata.from_yaml(depot / "meta.yml")
    infrastructure._ecrire_le_fragment_ssh(meta)
    texte = noms_hotes.FICHIER_HOSTS.read_text(encoding="utf-8")
    assert "10.10.20.12 web1.lab" in texte
    assert "10.10.20.14 db1.lab" in texte


def test_le_destroy_retire_les_noms_de_etc_hosts(
    depot: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    noms_hotes.FICHIER_HOSTS.write_text(
        noms_hotes.contenu_hosts(AVANT, "ansible", [("10.10.20.12", "web1.lab")]),
        encoding="utf-8",
    )
    monkeypatch.setattr(terraform, "is_available", lambda: True)
    monkeypatch.setattr(terraform, "init", lambda *a, **k: None)
    monkeypatch.setattr(terraform, "destroy", lambda *a, **k: None)
    monkeypatch.setattr(terraform, "hotes_hors_contrat", lambda meta: [])
    monkeypatch.setattr(infrastructure, "_cibles_terraform", lambda *a, **k: [])
    monkeypatch.setattr(destruction, "_handle_orphans_after_destroy", lambda *a, **k: True)
    monkeypatch.setattr(destruction, "_purge_snapshots_before_destroy", lambda *a, **k: None)

    resultat = runner.invoke(app, ["destroy", "--yes", "--lab-home", str(depot)])

    assert resultat.exit_code == 0, resultat.stdout
    assert noms_hotes.FICHIER_HOSTS.read_text(encoding="utf-8") == AVANT
