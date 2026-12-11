"""Une note n'est pas une réussite (issue #444).

`lab_state.calculer` déclarait un lab « validé » dès qu'une tentative existait,
quelle que soit sa note : un `check` à 0 ou à 67 sur 100 suffisait. `progress`
comptait de même tout lab noté parmi les « validés ».

La règle de réussite vit maintenant à un seul endroit, `get_lab_outcomes` :

- un lab ordinaire est réussi quand une tentative a passé TOUS ses tests. La
  note seule ne suffit pas, parce que les indices amputent le barème : un lab
  entièrement réussi avec un indice vaut moins que le maximum, et il est réussi ;
- un lab qui déclare `exam_passing_score` est réussi quand une tentative
  franchit ce seuil sans contrôle bloquant en échec.

Un lab noté sans réussite est « tenté ». Les tests interrogent le modèle
(`calculer`, `build_progress`), jamais un rendu Rich.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from dsoxlab.models.lab import LabDefinition
from dsoxlab.services import lab_state
from dsoxlab.services.progress_service import build_progress
from dsoxlab.sessions.store import get_best_scores, get_lab_outcomes, record_result

_LAB = """\
id: l1-demo
title: Demo lab
level: beginner
skills: [demo]
distros: [any]
doc_url: https://example.org/docs/demo/
runtime:
  type: shell
  workdir: challenge/work
"""


@pytest.fixture(autouse=True)
def xdg_jetable(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))


def _lab(tmp_path: Path, extra: str = "") -> tuple[Path, LabDefinition]:
    racine = tmp_path / "catalogue"
    base = racine / "labs" / "l1-demo"
    base.mkdir(parents=True)
    (racine / "meta.yml").write_text("repo:\n  id: essai\n  category: essai\n", encoding="utf-8")
    (base / "lab.yaml").write_text(_LAB + extra, encoding="utf-8")
    return racine, LabDefinition.from_yaml(base / "lab.yaml")


def _tentative(racine: Path, *, score: int, passes: int, total: int = 3,
               max_score: int = 100, bloquants: tuple[str, ...] = ()) -> None:
    record_result(
        racine, lab_id="l1-demo", section="l1", score=score, max_score=max_score,
        passed_tests=passes, total_tests=total, hints_used=0, blocking_failed=bloquants,
    )


@pytest.mark.parametrize(("score", "passes"), [(0, 0), (67, 2)])
def test_une_note_partielle_rend_le_lab_tente(tmp_path: Path, score: int, passes: int) -> None:
    racine, lab = _lab(tmp_path)
    _tentative(racine, score=score, passes=passes)

    etat = lab_state.calculer(racine, lab, "essai")

    assert etat.state == lab_state.ATTEMPTED
    assert etat.best_score == score


def test_tous_les_tests_reussis_rendent_le_lab_valide(tmp_path: Path) -> None:
    racine, lab = _lab(tmp_path)
    _tentative(racine, score=100, passes=3)

    assert lab_state.calculer(racine, lab, "essai").state == lab_state.VALIDATED


def test_une_reussite_avec_indice_reste_validee(tmp_path: Path) -> None:
    """Tous les tests passent, mais un indice a ramené la note à 85 : réussi."""
    racine, lab = _lab(tmp_path)
    _tentative(racine, score=85, passes=3)

    assert lab_state.calculer(racine, lab, "essai").state == lab_state.VALIDATED


def test_une_reussite_passee_n_est_pas_effacee_par_un_echec(tmp_path: Path) -> None:
    racine, lab = _lab(tmp_path)
    _tentative(racine, score=100, passes=3)
    _tentative(racine, score=33, passes=1)

    assert lab_state.calculer(racine, lab, "essai").state == lab_state.VALIDATED


@pytest.mark.parametrize(("score", "attendu"), [(75, lab_state.VALIDATED),
                                                (65, lab_state.ATTEMPTED)])
def test_le_seuil_d_une_epreuve_decide(tmp_path: Path, score: int, attendu: str) -> None:
    racine, lab = _lab(tmp_path, "lab_type: challenge\nexam_passing_score: 70\n")
    # Un test raté sur quatre : la note décide, pas l'unanimité des tests.
    _tentative(racine, score=score, passes=3, total=4)

    assert lab_state.calculer(racine, lab, "essai").state == attendu


def test_un_controle_bloquant_refuse_l_epreuve_malgre_le_seuil(tmp_path: Path) -> None:
    racine, lab = _lab(tmp_path, "lab_type: challenge\nexam_passing_score: 70\n")
    _tentative(racine, score=90, passes=3, total=4, bloquants=("test_critique",))

    assert lab_state.calculer(racine, lab, "essai").state == lab_state.ATTEMPTED


def test_progress_ne_compte_que_les_labs_reussis(tmp_path: Path) -> None:
    """`progress` et `status` disent la même chose sur la même tentative."""
    racine, lab = _lab(tmp_path)
    _tentative(racine, score=67, passes=2)

    scores = get_best_scores(racine, [lab.id])
    reussis = get_lab_outcomes(racine, {lab.id: 0})
    (bloc,) = build_progress([lab], scores, labs_reussis=reussis)

    assert bloc.validated == 0
    assert lab_state.calculer(racine, lab, "essai").state == lab_state.ATTEMPTED

    _tentative(racine, score=100, passes=3)
    (bloc,) = build_progress([lab], get_best_scores(racine, [lab.id]),
                             labs_reussis=get_lab_outcomes(racine, {lab.id: 0}))
    assert bloc.validated == 1


def test_une_tentative_qui_n_a_rien_mesure_n_est_pas_une_reussite(tmp_path: Path) -> None:
    """total_tests à 0 : pytest n'a rien collecté, rien n'est réussi."""
    racine, lab = _lab(tmp_path)
    _tentative(racine, score=0, passes=0, total=0)

    assert get_lab_outcomes(racine, {lab.id: 0}) == {lab.id: False}
