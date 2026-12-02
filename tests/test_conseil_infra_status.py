"""Un hôte qui ne répond pas encore renvoie vers `infra status`, pas `status`.

`dsoxlab status` donne l'état d'un lab ; la joignabilité des hôtes se lit dans
`dsoxlab infra status`. Les deux messages ci-dessous conseillaient la
première, vu par le test de livraison le 2026-12-02 après un `infra start`.
"""

from __future__ import annotations

from types import ModuleType

import pytest

from dsoxlab.i18n.strings import en, fr


@pytest.mark.parametrize("table", [en, fr], ids=["en", "fr"])
@pytest.mark.parametrize(
    "cle", ["status_cause_booting", "status_cause_ssh_refused", "status_cause_unreachable"],
)
def test_le_conseil_nomme_infra_status(table: ModuleType, cle: str) -> None:
    message = table.STRINGS[cle]
    assert "dsoxlab infra status" in message
