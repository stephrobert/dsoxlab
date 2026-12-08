"""Validation protégée : la commande `evaluate`, et ce que `run`, `check`, `submit` en savent.

Voir docs/decisions/0015-protected-validation.md (issue #424).

`check` et `submit` n'envoient rien. Dans un catalogue protégé, ils refusent de
noter et renvoient vers `evaluate`, la seule commande qui envoie, après avoir
montré ce qu'elle envoie et obtenu l'accord de l'apprenant. Exception : pour un
lab qui déclare un collecteur `content`, `check` joue les tests, qui écrivent le
fichier de mesures, sans rien inscrire.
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
from ..security.terminal import texte_affichable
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
    "lab_a_mettre_a_jour": "protege_lab_a_mettre_a_jour",
    "epreuve_inconnue": "protege_epreuve_inconnue",
    "non_ouvert": "protege_non_ouvert",
    "trop_gros": "protege_trop_gros",
    "schema": "protege_schema",
}


def _dire_le_refus(erreur: ErreurPortail) -> None:
    error(_("protege_refuse", statut=erreur.statut, code=texte_affichable(erreur.code)))
    if erreur.code == "quota":
        # `detail` porte l'attente en secondes rendue par le serveur.
        secondes = int(erreur.detail) if erreur.detail.isdigit() else 0
        note(_("protege_quota", minutes=max(1, -(-secondes // 60))))
        return
    cle = _CONSIGNES.get(erreur.code)
    if cle:
        note(_(cle))


def catalogue_protege(root: Path) -> bool:
    from ..services.validation_protegee import est_protege

    return est_protege(_read_repo(root))


def mesure_pour_envoi(root: Path, lab: LabDefinition) -> bool:
    """Vrai si les tests de ce lab protégé écrivent un fichier de mesures à envoyer.

    Un tel lab se vérifie en local par `check`, qui n'inscrit rien : la note et
    les points viennent du serveur, après `evaluate`.
    """
    return catalogue_protege(root) and any(spec.kind == "content" for spec in lab.collect)


def refuser_si_protege(root: Path, lab: LabDefinition, commande: str) -> None:
    """`check` et `submit` ne notent pas une épreuve protégée : la note vient du serveur."""
    if commande == "check" and mesure_pour_envoi(root, lab):
        return
    if catalogue_protege(root):
        error(_("protege_note_locale_refusee", commande=commande, lab_id=lab.id))
        raise typer.Exit(2)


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


def _libelle(critere: dict[str, Any], lang: str) -> str:
    libelles = critere.get("label")
    choix = (libelles.get(lang) or libelles.get("en")) if isinstance(libelles, dict) else None
    return texte_affichable(str(choix or critere.get("id", "?")))


def _dire_le_resultat(rep: dict[str, Any], lang: str) -> None:
    """Ce que le serveur a calculé : score, chaque critère, points et rang."""
    success(_("protege_score", score=rep["score"]))
    for titre, cle in (("protege_criteres", "criteria"), ("protege_conditions", "conditions")):
        lignes = [c for c in rep.get(cle) or [] if isinstance(c, dict)]
        if not lignes:
            continue
        info(_(titre))
        for critere in lignes:
            marque = "✔" if critere.get("passed") is True else "✘"
            console.print(f"  {marque} {_libelle(critere, lang)}", markup=False, highlight=False, emoji=False)
    meilleur = rep.get("best")
    if isinstance(rep.get("points"), int) and isinstance(meilleur, dict) and isinstance(meilleur.get("points"), int):
        info(_("protege_points", points=rep["points"], palier=rep.get("tier", "?"), meilleur=meilleur["points"]))
    if isinstance(rep.get("rank"), int):
        info(_("protege_rang", rang=rep["rank"]))
    note(_("protege_limite"))


@app.command("evaluate", help=_("cmd_evaluate_help"))
def evaluate(
    lab_id: Annotated[str | None, typer.Argument(help=_("cmd_evaluate_arg"), autocompletion=_complete_lab_id)] = None,
    yes: Annotated[bool, typer.Option("--yes", "-y", help=_("opt_evaluate_yes"))] = False,
    lab_home: LabHomeOption = None,
) -> None:
    from ..services import validation_protegee as vp

    root = _root(lab_home)
    lang = _lang(root)
    lab = _resolve_lab(root, lab_id, lang)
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

    doc = vp.document(root, repo_meta, lab, vp.collecter(lab), __version__)
    _obtenir_l_accord(portail.api, doc["observations"], yes)

    with _verrou(root, "evaluate"):
        try:
            statut, rep = vp.envoyer(portail, lab.id, vp.a_envoyer(root, lab, doc))
        except SansSession as absence:
            error(_(absence.cle, **absence.params))
            note(_("protege_connectez_vous"))
            raise typer.Exit(2) from None
        except ErreurPortail as erreur:
            _dire_le_refus(erreur)
            raise typer.Exit(2) from None

        if statut == 422:
            manquantes = rep.get("missing")
            noms = ", ".join(texte_affichable(str(n)) for n in manquantes) if isinstance(manquantes, list) else "?"
            warn(_("protege_non_evalue", noms=noms, lab_id=lab.id))
            raise typer.Exit(2)
        # Le résultat vit sur le serveur, qui l'a calculé. Rien n'est écrit dans
        # `.dsoxlab.db` : une note locale serait une copie falsifiable, et la
        # renvoyer au portail par `push` serait circulaire.
        vp.oublier_envoi(root, lab)

    _dire_le_resultat(rep, lang)
