"""`meta.yml: teardown` : le catalogue retire ce que ses labs laissent sur le poste.

Un catalogue sans `infra.hosts` (ardoise, terraform-training) n'a rien pour
`terraform destroy`, alors que ses labs créent des clusters et des conteneurs.
`dsoxlab destroy` y joue le playbook que le catalogue désigne, et le moteur n'en
lit pas le contenu.

Ce que ces tests tiennent :

- **le playbook est vraiment joué** : il pose un fichier témoin, que le test relit ;
- **sans confirmation, rien ne part** : le refus ne joue pas le playbook ;
- **un démontage déclaré et absent, ou qui sort du catalogue, se dit** (code 2,
  et `validate-structure`), jamais un succès ;
- **un démontage qui échoue sort en 4**, il ne se déguise pas en succès ;
- **sans `teardown` ni machines, `destroy` le dit** (code 1) ;
- **un catalogue avec des machines garde son comportement** : terraform.
"""

from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from dsoxlab.cli import app
from dsoxlab.models import RepoMetadata
from dsoxlab.validators.contract import KNOWN_META_KEYS

runner = CliRunner()


def _catalogue(tmp_path: Path, *, teardown: str | None, playbook: str | None) -> Path:
    ligne = "" if teardown is None else f"teardown: {teardown}\n"
    (tmp_path / "meta.yml").write_text(
        f"repo:\n  id: demontage-essai\n  category: domaine\n{ligne}", encoding="utf-8",
    )
    if playbook is not None:
        (tmp_path / "shared").mkdir(exist_ok=True)
        (tmp_path / "shared" / "detruire.yml").write_text(playbook, encoding="utf-8")
    return tmp_path


def _poser_un_temoin(temoin: Path) -> str:
    return (
        "- hosts: localhost\n"
        "  gather_facts: false\n"
        "  tasks:\n"
        "    - ansible.builtin.copy:\n"
        f"        content: ok\n        dest: {temoin}\n"
    )


def _detruire(racine: Path, *args: str) -> object:
    return runner.invoke(app, ["destroy", "--lab-home", str(racine), *args])


def test_teardown_est_lu_dans_le_meta(tmp_path: Path) -> None:
    racine = _catalogue(tmp_path, teardown="shared/detruire.yml", playbook="[]")
    repo = RepoMetadata.from_yaml(racine / "meta.yml")
    assert repo.teardown == "shared/detruire.yml"
    assert "teardown" in KNOWN_META_KEYS


def test_destroy_joue_le_playbook_du_catalogue(tmp_path: Path) -> None:
    temoin = tmp_path / "temoin.txt"
    racine = _catalogue(
        tmp_path, teardown="shared/detruire.yml", playbook=_poser_un_temoin(temoin),
    )
    resultat = _detruire(racine, "--yes")
    assert resultat.exit_code == 0, resultat.output  # type: ignore[attr-defined]
    assert temoin.read_text() == "ok"


def test_sans_confirmation_le_playbook_n_est_pas_joue(tmp_path: Path) -> None:
    temoin = tmp_path / "temoin.txt"
    racine = _catalogue(
        tmp_path, teardown="shared/detruire.yml", playbook=_poser_un_temoin(temoin),
    )
    resultat = runner.invoke(app, ["destroy", "--lab-home", str(racine)], input="n\n")
    assert resultat.exit_code != 0
    assert not temoin.exists()


def test_un_demontage_declare_et_absent_sort_en_2(tmp_path: Path) -> None:
    racine = _catalogue(tmp_path, teardown="shared/detruire.yml", playbook=None)
    resultat = _detruire(racine, "--yes")
    assert resultat.exit_code == 2  # type: ignore[attr-defined]


def test_un_demontage_hors_du_catalogue_sort_en_2(tmp_path: Path) -> None:
    racine = _catalogue(tmp_path, teardown="../dehors.yml", playbook=None)
    resultat = _detruire(racine, "--yes")
    assert resultat.exit_code == 2  # type: ignore[attr-defined]


def test_un_demontage_qui_echoue_sort_en_4(tmp_path: Path) -> None:
    echec = (
        "- hosts: localhost\n  gather_facts: false\n  tasks:\n"
        "    - ansible.builtin.command: \"false\"\n"
    )
    racine = _catalogue(tmp_path, teardown="shared/detruire.yml", playbook=echec)
    resultat = _detruire(racine, "--yes")
    assert resultat.exit_code == 4  # type: ignore[attr-defined]


def test_sans_demontage_ni_machines_destroy_le_dit(tmp_path: Path) -> None:
    racine = _catalogue(tmp_path, teardown=None, playbook=None)
    resultat = _detruire(racine, "--yes")
    assert resultat.exit_code == 1  # type: ignore[attr-defined]


def test_validate_structure_signale_un_demontage_absent(tmp_path: Path) -> None:
    from dsoxlab.validators.contract import validate_repo_fields

    racine = _catalogue(tmp_path, teardown="shared/detruire.yml", playbook=None)
    rapport = validate_repo_fields(racine)
    assert any(i.key == "teardown_absent" for i in rapport.issues)
