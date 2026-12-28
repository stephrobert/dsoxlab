"""Installer les collections d'un catalogue quand Galaxy est en panne (issue #538).

Le 2026-12-26 au soir, galaxy.ansible.com répondait 503. `doctor --fix`
échouait alors sur l'installation des collections, et tout ce qui suit en
dépend : sur un poste neuf, aucun lab `vm` ne se jouait, et le test de
livraison de la 0.13.14 sortait rouge sur huit étapes.

Mesuré pendant la panne : une collection déclarée par son dépôt Git
(`type: git`, sur un tag) s'installe sans Galaxy, pourvu que ses dépendances
soient déclarées de la même façon. Le catalogue fournit donc un
`requirements.git.yml` à côté de son `requirements.yml`, au format
d'ansible-galaxy. `doctor --fix` essayait d'abord Galaxy, et ne jouait ce
repli que si l'installation échouait.

Depuis le 2026-12-28, Galaxy n'est plus essayé du tout (voir
`test_collections_git_seulement.py`). Restent ici les tests du mécanisme
générique : un correctif qui déclare un repli le joue quand il échoue.
"""

from __future__ import annotations

import pytest

from dsoxlab.cli import diagnostic
from dsoxlab.services.doctor_controles.modele import Fix, _fix
from dsoxlab.utils.shell import CommandResult

# ── Ce que doctor --fix joue ───────────────────────────────────────────────


def _commandes_jouees(
    monkeypatch: pytest.MonkeyPatch, codes: dict[str, int]
) -> list[str]:
    jouees: list[str] = []

    def faux_run(cmd: list[str], **kwargs: object) -> CommandResult:
        jouees.append(cmd[-1])
        return CommandResult(returncode=codes[cmd[-1]], stdout="", stderr="")

    monkeypatch.setattr(diagnostic, "run_command", faux_run)
    return jouees


def _correctif() -> Fix:
    return _fix(["galaxy", "principal"], repli=[["galaxy", "repli"]])


def test_le_repli_part_quand_galaxy_echoue(monkeypatch: pytest.MonkeyPatch) -> None:
    jouees = _commandes_jouees(monkeypatch, {"principal": 1, "repli": 0})
    assert diagnostic._executer_correctif(_correctif()) == 0
    assert jouees == ["principal", "repli"]


def test_le_repli_ne_part_pas_quand_galaxy_repond(monkeypatch: pytest.MonkeyPatch) -> None:
    jouees = _commandes_jouees(monkeypatch, {"principal": 0, "repli": 0})
    assert diagnostic._executer_correctif(_correctif()) == 0
    assert jouees == ["principal"]


def test_un_repli_en_echec_rend_son_code(monkeypatch: pytest.MonkeyPatch) -> None:
    jouees = _commandes_jouees(monkeypatch, {"principal": 1, "repli": 4})
    assert diagnostic._executer_correctif(_correctif()) == 4
    assert jouees == ["principal", "repli"]


def test_un_correctif_sans_repli_s_arrete_au_premier_echec(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    jouees = _commandes_jouees(monkeypatch, {"principal": 3, "repli": 0})
    assert diagnostic._executer_correctif(_fix(["galaxy", "principal"])) == 3
    assert jouees == ["principal"]
