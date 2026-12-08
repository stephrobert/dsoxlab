"""Validation protégée : la commande `evaluate`, et ce que `run`, `check`, `submit` en savent.

Voir docs/decisions/0015-protected-validation.md (POC, issue #424).

`check` et `submit` n'envoient toujours rien. Dans un catalogue protégé, ils
refusent de noter et renvoient vers `evaluate`, la seule commande qui envoie,
après avoir montré ce qu'elle envoie et obtenu l'accord de l'apprenant.
Exception : pour un lab qui déclare un collecteur `content`, `check` joue les
tests, qui écrivent le fichier de mesures, sans rien inscrire.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Annotated, Any

import typer

from .. import __version__
from ..i18n import _
from ..models.lab import LabDefinition
from ..reporting import error, info, note, success, warn
from ..reporting.console import console
from ..sync import ErreurPortail, SansSession, SyncIndisponible
from ._commun import (
    LabHomeOption,
    _complete_lab_id,
    _lang,
    _read_repo,
    _resolve_lab,
    _root,
    _verrou,
)
from ._socle import app

#: Le geste qui suit chaque refus du serveur.
_CONSIGNES = {
    "injoignable": "protege_injoignable",
    "version": "protege_version",
    "tentative_consommee": "protege_tentative_consommee",
    "tentative_expiree": "protege_tentative_expiree",
    "tentative_abandonnee": "protege_tentative_abandonnee",
    "tentative_inconnue": "protege_tentative_inconnue",
    "epreuve_inconnue": "protege_epreuve_inconnue",
}


def _dire_le_refus(erreur: ErreurPortail) -> None:
    error(_("protege_refuse", statut=erreur.statut, code=erreur.code))
    if erreur.code == "quota":
        # `detail` porte l'attente en secondes rendue par le serveur.
        secondes = int(erreur.detail) if erreur.detail.isdigit() else 0
        note(_("protege_quota", minutes=max(1, -(-secondes // 60))))
        return
    cle = _CONSIGNES.get(erreur.code)
    if cle:
        note(_(cle))


def mesure_pour_envoi(root: Path, lab: LabDefinition) -> bool:
    """Vrai si les tests de ce lab protégé écrivent un fichier de mesures à envoyer.

    Un tel lab se vérifie en local par `check`, qui n'inscrit rien : la note et
    les points viennent du serveur, après `evaluate`.
    """
    from ..services.validation_protegee import est_protege

    return est_protege(_read_repo(root)) and any(spec.kind == "content" for spec in lab.collect)


def refuser_si_protege(root: Path, lab: LabDefinition, commande: str) -> None:
    """`check` et `submit` ne notent pas une épreuve protégée : la note vient du serveur."""
    from ..services.validation_protegee import est_protege

    if commande == "check" and mesure_pour_envoi(root, lab):
        return
    if est_protege(_read_repo(root)):
        error(_("protege_note_locale_refusee", commande=commande, lab_id=lab.id))
        raise typer.Exit(2)


def ouvrir_si_protege(root: Path, lab: LabDefinition) -> dict[str, Any] | None:
    """Pour `run` : ouvre une tentative si le catalogue est protégé, et rend ses paramètres.

    ``None`` pour un catalogue ordinaire : `run` se comporte exactement comme
    avant. Toute impossibilité d'ouvrir une tentative arrête `run` (code 2) :
    une épreuve protégée préparée sans variante n'aurait rien à noter.
    """
    from ..services import validation_protegee as vp

    repo_meta = _read_repo(root)
    if not vp.est_protege(repo_meta):
        return None
    assert repo_meta is not None
    try:
        portail = vp.portail(repo_meta)
        tentative, params = vp.ouvrir_tentative(portail, root, repo_meta, lab)
    except SyncIndisponible as refus:
        error(_(refus.cle, **refus.params))
        raise typer.Exit(2) from None
    except SansSession as absence:
        error(_(absence.cle, **absence.params))
        note(_("protege_connectez_vous"))
        raise typer.Exit(2) from None
    except ErreurPortail as erreur:
        _dire_le_refus(erreur)
        raise typer.Exit(2) from None
    info(_("protege_tentative_ouverte", attempt_id=tentative.attempt_id))
    return params


def _lisible(texte: str) -> str:
    """Le texte tel qu'il part, les caractères de contrôle rendus visibles."""
    return "".join(c if c in "\n\t" or c.isprintable() else repr(c)[1:-1] for c in texte)


def _montrer(observations: dict[str, Any]) -> None:
    """Le JSON des observations, puis chaque fichier envoyé, ligne par ligne."""
    fichiers = {
        nom: obs for nom, obs in observations.items()
        if isinstance(obs, dict) and isinstance(obs.get("content"), str)
    }
    resume = {
        nom: {k: v for k, v in obs.items() if k != "content"} if nom in fichiers else obs
        for nom, obs in observations.items()
    }
    console.print_json(json.dumps(resume, ensure_ascii=False))
    for obs in fichiers.values():
        info(_("protege_envoi_fichier", chemin=obs["path"], octets=len(obs["content"].encode())))
        console.print(_lisible(obs["content"]), markup=False, highlight=False, emoji=False, soft_wrap=True)


def _obtenir_l_accord(api: str, observations: dict[str, Any], yes: bool) -> None:
    """Montre exactement ce qui part, et n'envoie rien sans accord."""
    info(_("protege_envoi_titre", api=api))
    _montrer(observations)
    if yes:
        return
    if not sys.stdin.isatty():
        error(_("protege_sans_terminal"))
        raise typer.Exit(2)
    if not typer.confirm(_("protege_consentement"), default=False):
        info(_("protege_rien_envoye"))
        raise typer.Exit(1)


def _dire_le_verdict(lab_id: str, rep: dict[str, Any], score: int, seuil: int, rates: tuple[str, ...]) -> None:
    """Le verdict du serveur, les critères ratés, le reçu et la limite. Sort en 1 sur un échec.

    Sur un échec, le serveur ne rend NI score NI critères : les donner ferait de
    chaque tentative une sonde pour deviner la réponse.
    """
    passed = rep.get("verdict") == "passed"
    if rep.get("rejoue"):
        info(_("protege_rejoue"))
    if passed:
        success(_("protege_reussi", score=score, seuil=seuil))
    else:
        error(_("protege_echoue_sans_detail", seuil=seuil))
    if rates:
        info(_("protege_criteres_rates"))
        for nom in rates:
            console.print(f"  ✘ {nom.replace('_', ' ')}")
    recu = rep.get("receipt")
    if isinstance(recu, dict) and recu.get("signature"):
        note(_("protege_recu", signature=str(recu["signature"])[:16]))
    # ADR-0015 point 10 : sans mention lisible, on ne promet pas plus que « déclaré ».
    note(_("protege_preuve_rejouee" if rep.get("evidence") == "replayed" else "protege_limite"))
    if not passed:
        note(_("protege_nouvelle_tentative", lab_id=lab_id))
        raise typer.Exit(1)


@app.command("evaluate", help=_("cmd_evaluate_help"))
def evaluate(
    lab_id: Annotated[str | None, typer.Argument(help=_("cmd_evaluate_arg"), autocompletion=_complete_lab_id)] = None,
    yes: Annotated[bool, typer.Option("--yes", "-y", help=_("opt_evaluate_yes"))] = False,
    lab_home: LabHomeOption = None,
) -> None:
    from ..services import validation_protegee as vp

    root = _root(lab_home)
    lab = _resolve_lab(root, lab_id, _lang(root))
    repo_meta = _read_repo(root)
    if not vp.est_protege(repo_meta):
        error(_("protege_catalogue_ordinaire", lab_id=lab.id))
        raise typer.Exit(2)
    assert repo_meta is not None
    try:
        portail = vp.portail(repo_meta)
    except SyncIndisponible as refus:
        error(_(refus.cle, **refus.params))
        raise typer.Exit(2) from None

    tentative = vp.lire_tentative(root, lab)
    if tentative is None:
        error(_("protege_sans_tentative", lab_id=lab.id))
        raise typer.Exit(2)

    doc = vp.document_en_attente(root, lab)
    if doc is None:
        doc = vp.document(root, repo_meta, lab, tentative, vp.collecter(lab), __version__)
    else:
        # Un envoi précédent est resté sans réponse : on renvoie le même.
        info(_("protege_renvoi", collected_at=str(doc.get("collected_at", "?"))))

    _obtenir_l_accord(portail.api, doc["observations"], yes)
    vp.garder_document(root, lab, doc)

    with _verrou(root, "evaluate"):
        try:
            statut, rep = vp.evaluer(portail, doc)
        except SansSession as absence:
            error(_(absence.cle, **absence.params))
            note(_("protege_connectez_vous"))
            raise typer.Exit(2) from None
        except ErreurPortail as erreur:
            _dire_le_refus(erreur)
            raise typer.Exit(2) from None

        if statut == 422:
            # Collecte incomplète : rien n'est noté, la tentative reste ouverte,
            # et la prochaine évaluation recollecte.
            vp.oublier_document(root, lab)
            manquantes = rep.get("missing")
            warn(_("protege_non_evalue", count=len(manquantes) if isinstance(manquantes, list) else 0))
            raise typer.Exit(2)
        # ADR-0015 : le résultat vit sur le serveur, qui l'a calculé. Rien n'est
        # écrit dans `.dsoxlab.db` : une note locale serait une copie
        # falsifiable, et la renvoyer au portail par `push` serait circulaire.
        criteres = [c for c in rep.get("criteria", []) if isinstance(c, dict)]
        score = int(rep.get("score", 0))
        seuil = int(rep.get("passing_score", 0))
        rates = tuple(str(c["id"]) for c in criteres if c.get("state") != "satisfied")
        vp.clore_tentative(root, lab)

    _dire_le_verdict(lab.id, rep, score, seuil, rates)
