"""Le lab de démonstration nomme ses critères en français correct (issue #472).

Sans bloc ``criteria``, le libellé vient du nom de la fonction de test : ``test_le_mot_de_l_indice``
devenait « le mot de l indice », sans apostrophe. C'est le premier lab que voit tout apprenant, et il
est filmé dans le tutoriel vidéo.
"""
from __future__ import annotations

import ast
from pathlib import Path

import pytest

from dsoxlab.models.lab import LabDefinition

LAB = Path(__file__).resolve().parents[1] / "src" / "dsoxlab" / "templates" / "demo" / "labs" / "demo" / "premiers-pas"


def _fonctions_de_test() -> set[str]:
    module = ast.parse((LAB / "challenge" / "tests" / "test_functional.py").read_text(encoding="utf-8"))
    return {n.name for n in module.body if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")}


@pytest.mark.parametrize("lang", ["en", "fr"])
def test_chaque_test_de_la_demo_appartient_a_un_critere_nomme(lang: str) -> None:
    lab = LabDefinition.from_yaml(LAB / "lab.yaml", lang)
    couverts = [t for c in lab.criteria for t in c.tests]
    assert sorted(couverts) == sorted(_fonctions_de_test()), "un test sans critère retombe sur son nom de fonction"
    assert all(c.label for c in lab.criteria)


def test_les_criteres_francais_gardent_leur_apostrophe() -> None:
    libelles = [c.label for c in LabDefinition.from_yaml(LAB / "lab.yaml", "fr").criteria]
    assert any("l'indice" in libelle for libelle in libelles), libelles
    assert not any(" de l " in f" {libelle} " for libelle in libelles), libelles


def test_check_en_politique_full_affiche_le_libelle_du_critere() -> None:
    """Le `check` d'un lab guidé (politique `full`) lisait le nom de la fonction, même avec des critères
    déclarés : « le mot de l indice » restait à l'écran, alors que l'espace affichait le bon libellé."""
    from dsoxlab.services.lab_service import EchecDeTest
    from dsoxlab.services.politique_affichage import nommer_par_critere

    lab = LabDefinition.from_yaml(LAB / "lab.yaml", "fr")
    echecs = [EchecDeTest("test_le_mot_de_l_indice", "reponses/indice.txt manquant."), EchecDeTest("test_autre")]
    nommes = nommer_par_critere(lab, echecs)
    assert [e.phrase for e in nommes] == ["Le mot de l'indice", "autre"]
    assert nommes[0].message == "reponses/indice.txt manquant.", "le message de l'auteur ne change pas"
    assert nommes[0].nom == "test_le_mot_de_l_indice", "le nom reste celui de pytest, pour --json"


@pytest.mark.parametrize(("lang", "attendu", "absent"), [
    ("en", "missing", "manquant"),
    ("fr", "Créez", "Crée le"),
])
def test_le_message_de_reparation_suit_la_langue(
    lang: str, attendu: str, absent: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Sous DSOXLAB_LANG=en, la démo répondait « reponses/cours.txt manquant… Crée le fichier » :
    du français, au tutoiement, à un apprenant anglophone."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("demo_tests", LAB / "challenge" / "tests" / "test_functional.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("DSOXLAB_LANG", lang)
    with pytest.raises(AssertionError) as echec:
        module.test_le_mot_du_cours()
    assert attendu in str(echec.value)
    assert absent not in str(echec.value)


def test_les_criteres_anglais_sont_en_anglais() -> None:
    libelles = [c.label for c in LabDefinition.from_yaml(LAB / "lab.yaml", "en").criteria]
    assert any("hint" in libelle.lower() for libelle in libelles), libelles
