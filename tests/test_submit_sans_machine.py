"""`submit` ne conseille `dsoxlab destroy` que pour un lab qui a des machines (issue #470).

Mesuré en 0.13.4 sur le lab de démonstration (runtime `shell`, aucune machine) : « Vous pouvez
enchaîner avec dsoxlab run <lab> ou libérer l'infra avec dsoxlab destroy ». Il n'y a rien à
détruire, et l'apprenant cherche quelle infrastructure il aurait montée.
"""
from __future__ import annotations

import pytest

from dsoxlab.cli.progression import _cle_de_la_suite
from dsoxlab.i18n.strings import en as EN
from dsoxlab.i18n.strings import fr as FR


@pytest.fixture(autouse=True)
def _hors_du_sous_shell(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DSOXLAB_LAB_SESSION", raising=False)


def test_un_lab_sans_machine_ne_parle_pas_de_destroy() -> None:
    cle = _cle_de_la_suite(refusee=False, machines=False)
    for table in (FR.STRINGS, EN.STRINGS):
        assert "destroy" not in table[cle], table[cle]
        assert "dsoxlab run" in table[cle]


def test_un_lab_avec_machines_garde_le_conseil_destroy() -> None:
    cle = _cle_de_la_suite(refusee=False, machines=True)
    for table in (FR.STRINGS, EN.STRINGS):
        assert "dsoxlab destroy" in table[cle]


def test_un_refus_reste_un_refus_avec_ou_sans_machine() -> None:
    assert _cle_de_la_suite(refusee=True, machines=False) == "submit_done_refus"
    assert _cle_de_la_suite(refusee=True, machines=True) == "submit_done_refus"
