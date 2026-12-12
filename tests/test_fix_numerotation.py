"""Le plan restreint de `doctor --fix --zellij` numérote ses étapes à partir de 1 (issue #471).

Mesuré en 0.13.4 sur une VM neuve où Docker et Zellij manquaient : « Plan : 1 étape(s) », puis
« 2. cd $(mktemp -d) && A=zellij-… » et « ✔ 2. Installer Zellij ». L'étape gardait le numéro qu'elle
avait dans le plan complet, avant le filtre : l'apprenant cherchait une étape 1 absente.
"""
from __future__ import annotations

from dsoxlab.services.doctor_etapes import Etape
from dsoxlab.services.remediation import PlanCorrection, restreindre


def _etape(cle: str, numero: int) -> Etape:
    return Etape(cle=cle, controles=[], remede=None, numero=numero)


def test_le_plan_restreint_repart_de_1() -> None:
    plan = PlanCorrection(sans_sudo=[_etape("docker", 1), _etape("zellij", 2)])
    restreint = restreindre(plan, frozenset({"zellij"}))
    assert [(e.cle, e.numero) for e in restreint.sans_sudo] == [("zellij", 1)]


def test_la_renumerotation_suit_l_ordre_d_origine_entre_les_listes() -> None:
    plan = PlanCorrection(
        sans_sudo=[_etape("a", 1), _etape("zellij", 4)],
        root=[_etape("docker", 3), _etape("b", 2)],
        manuelles=[_etape("c", 5)],
    )
    restreint = restreindre(plan, frozenset({"zellij", "docker"}))
    assert [(e.cle, e.numero) for e in restreint.root] == [("docker", 1)]
    assert [(e.cle, e.numero) for e in restreint.sans_sudo] == [("zellij", 2)]
    assert restreint.manuelles == []


def test_sans_restriction_le_plan_ne_change_pas() -> None:
    plan = PlanCorrection(sans_sudo=[_etape("docker", 1), _etape("zellij", 2)])
    assert restreindre(plan, None) is plan
    assert [e.numero for e in plan.sans_sudo] == [1, 2]
