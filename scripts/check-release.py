#!/usr/bin/env python3
"""Vérifie qu'un tag de release peut être posé sans rien casser.

Le garde-fou du workflow arrive trop tard : il parle une fois le tag poussé,
et il faut alors le supprimer des deux côtés. PyPI, lui, est définitif — un
numéro de version consommé ne se réutilise jamais. D'où ce contrôle local,
qui rejoue à froid les cinq étapes que RELEASING confie à la vigilance
humaine, et qui a un cas de figure réel derrière chaque test.

Le pendant existe pour l'APRÈS. Le workflow vert ne prouve pas que la version
est installable : à la publication de la 0.1.42, l'upload avait bien reçu deux
« 200 OK » de PyPI, la page projet répondait, et pourtant l'index simple, le
seul que lisent pip et uv, ne listait pas encore la version. Un « c'est
publié » fondé sur le statut du workflow était faux pendant plusieurs minutes.

Usage :
    python3 scripts/check-release.py           # déduit la version du pyproject
    python3 scripts/check-release.py v0.1.28   # vérifie un tag précis
    python3 scripts/check-release.py --publiee # APRÈS le tag : est-ce arrivé ?
    python3 scripts/check-release.py --ci-verifiee   # CI vue verte à la main

Sortie 0 : le tag peut être posé, la commande exacte est affichée.
Sortie 1 : au moins un contrôle a échoué, chacun dit quoi corriger.
Sortie 2 : rien n'est faux, mais il est trop tôt. Relancer plus tard.

``--ci-verifiee`` n'existe que pour le cas où `gh` est absent ou muet. Sans lui,
une CI dont l'état n'a pas pu être lu vaut « trop tôt » et non « tout est bon » :
ne pas savoir et savoir que ce n'est pas vert appellent la même décision, celle
de ne pas taguer.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent

VERT, ROUGE, JAUNE, GRAS, RAZ = (
    "\033[32m", "\033[31m", "\033[33m", "\033[1m", "\033[0m"
)


class Rapport:
    """Accumule les verdicts pour tout afficher, même après un échec.

    S'arrêter au premier problème ferait relancer le script cinq fois de
    suite. On veut la liste complète en une passe.
    """

    def __init__(self) -> None:
        self.echecs: list[str] = []
        self.attentes: list[str] = []
        # Accumulée comme les deux autres : une note n'empêche pas de taguer,
        # mais un test doit pouvoir vérifier qu'elle a bien été posée, sans
        # lire la sortie affichée.
        self.notes: list[str] = []

    def ok(self, titre: str, detail: str = "") -> None:
        suffixe = f" {detail}" if detail else ""
        print(f"  {VERT}✔{RAZ} {titre}{suffixe}")

    def ko(self, titre: str, quoi_faire: str) -> None:
        print(f"  {ROUGE}✘{RAZ} {titre}")
        print(f"      {quoi_faire}")
        self.echecs.append(titre)

    def note(self, titre: str, detail: str) -> None:
        """Information : n'empêche pas de taguer."""
        self.notes.append(titre)
        print(f"  {JAUNE}!{RAZ} {titre}")
        print(f"      {detail}")

    def attendre(self, titre: str, detail: str) -> None:
        """Rien n'est faux, mais il est trop tôt pour taguer.

        Distinct d'un échec : il n'y a rien à corriger, seulement à
        attendre. Distinct d'une note : conclure « tout est bon » ici
        reviendrait à encourager ce que RELEASING interdit.
        """
        print(f"  {JAUNE}⏳{RAZ} {titre}")
        print(f"      {detail}")
        self.attentes.append(titre)


def git_resultat(*args: str) -> subprocess.CompletedProcess[str]:
    # check=False : plusieurs appelants attendent un code retour non nul comme
    # RÉPONSE (un tag inconnu, un `ls-remote` hors ligne). C'est à eux de
    # décider ce qu'il signifie, pas à subprocess de lever.
    return subprocess.run(
        ["git", *args], cwd=RACINE, capture_output=True, text=True, check=False
    )


def git(*args: str) -> str:
    """La sortie standard de git, vide si la commande a échoué.

    Attention en l'appelant : une sortie vide ne distingue pas « git a répondu
    rien » de « git a échoué ». Là où cette confusion transformerait un rouge en
    vert, passer par :func:`git_resultat` et lire le code retour.
    """
    return git_resultat(*args).stdout.strip()


def version_empaquetee() -> str | None:
    m = re.search(
        r'^version = "([^"]+)"',
        (RACINE / "pyproject.toml").read_text(encoding="utf-8"),
        re.MULTILINE,
    )
    return m.group(1) if m else None


def _verifier_arbre(r: Rapport) -> None:
    """Ce que le tag figerait, et ce qu'il laisserait derrière lui.

    Deux questions, et une seule bloque. Un fichier **suivi** modifié rend le
    tag menteur : il figerait un commit qui ne correspond pas à ce qu'on a sous
    les yeux. Un fichier **non suivi**, lui, n'entre dans aucun commit ; il ne
    peut que signaler un `git add` oublié, ce qu'aucun script ne sait trancher à
    la place de qui écrit le code.

    Les confondre coûtait cher ici : l'environnement de ce dépôt monte en
    permanence des nœuds `/dev/null` à la racine (`.bashrc`, `.gitconfig`,
    `.idea`, `.mcp.json`…), que `git status --porcelain` liste en non suivis.
    Le contrôle passait ou échouait selon que ces montages étaient visibles au
    moment de l'appel, c'est-à-dire par intermittence, dans l'outil même qui
    garde une publication définitive. Un garde-fou qui se déclenche au hasard
    finit contourné, et c'est alors tout le contrôle qui ne sert plus.
    """
    # Garde-fou : « rien à signaler » vaut feu vert, or un git en échec rend lui
    # aussi une sortie vide. On lit le code retour pour distinguer les deux.
    suivis = git_resultat("status", "--porcelain", "--untracked-files=no")
    if suivis.returncode != 0:
        r.ko(
            "Impossible de lire l'état de l'arbre de travail",
            f"git status a échoué : {suivis.stderr.strip() or 'sans message'}",
        )
        return
    if suivis.stdout.strip():
        r.ko(
            "L'arbre de travail n'est pas propre",
            "Committe ou remise tes modifications : le tag figerait un état "
            "que personne d'autre n'a.",
        )
    else:
        r.ok("Arbre de travail propre")

    tous = git_resultat("status", "--porcelain")
    if tous.returncode != 0:
        return
    non_suivis = [
        ligne[3:] for ligne in tous.stdout.splitlines() if ligne.startswith("?? ")
    ]
    if non_suivis:
        apercu = ", ".join(sorted(non_suivis)[:6])
        reste = f" (et {len(non_suivis) - 6} autres)" if len(non_suivis) > 6 else ""
        r.note(
            f"{len(non_suivis)} fichier(s) non suivi(s), qui n'iront pas dans le tag",
            f"{apercu}{reste}\n"
            "      Si l'un d'eux devait être publié, il manque un git add : "
            "la version partirait sans lui.",
        )


def _verifier_branche(r: Rapport) -> None:
    branche = git("rev-parse", "--abbrev-ref", "HEAD")
    if branche != "main":
        r.ko(
            f"Branche courante : {branche}",
            "Place-toi sur main : c'est le commit fusionné qui doit être "
            "publié, pas une branche de travail.",
        )
        return
    subprocess.run(["git", "fetch", "-q", "origin"], cwd=RACINE, check=False)
    local, distant = git("rev-parse", "HEAD"), git("rev-parse", "origin/main")
    if local != distant:
        r.ko(
            "main diverge de origin/main",
            "Lance « git pull ». Taguer un commit local non poussé produit un "
            "tag qui ne référence rien de public.",
        )
    else:
        r.ok("Sur main, à jour avec origin")


def _verifier_tag(r: Rapport, tag: str, version: str) -> None:
    # Le défaut vécu deux fois : v0.1.22 a republié 0.1.21, et v0.1.25 a
    # publié 0.1.26 sous son propre nom.
    if tag.lstrip("v") != version:
        r.ko(
            f"Le tag {tag} ne correspond pas à la version empaquetée {version}",
            "Tague le commit qui porte le bon bump, ou aligne pyproject.toml "
            "avant de taguer. C'est exactement ce qui a produit les trous "
            "0.1.22 et 0.1.25 sur PyPI.",
        )
    else:
        r.ok(f"Le tag {tag} correspond à la version empaquetée")

    if tag in git("tag").splitlines():
        r.ko(
            f"Le tag {tag} existe déjà en local",
            f"Supprime-le (git tag -d {tag}) ou choisis une autre version.",
        )
    else:
        r.ok(f"Le tag {tag} est libre en local")


def _verifier_changelog(r: Rapport, version: str) -> None:
    # Le projet est bilingue : une entrée en anglais seul est incomplète, et
    # release.yml extrait la section du CHANGELOG pour en faire les notes.
    # Sans section, la Release sort avec « Release X.Y.Z » et rien d'autre.
    for nom in ("CHANGELOG.md", "CHANGELOG.fr.md"):
        contenu = (RACINE / nom).read_text(encoding="utf-8")
        if re.search(rf"^## \[{re.escape(version)}\]", contenu, re.MULTILINE):
            r.ok(f"{nom} décrit la version {version}")
        else:
            r.ko(
                f"{nom} n'a pas de section [{version}]",
                "Ajoute-la : le workflow en tire les notes de release, sinon "
                "elles sortent vides.",
            )


def _verifier_lock(r: Rapport, version: str) -> None:
    lock = (RACINE / "uv.lock").read_text(encoding="utf-8")
    if re.search(
        rf'name = "dsoxlab"\nversion = "{re.escape(version)}"', lock
    ):
        r.ok("uv.lock est aligné sur la version")
    else:
        r.ko(
            "uv.lock ne connaît pas cette version",
            "Lance « uv lock » et committe le résultat.",
        )


def _verifier_pypi(r: Rapport, version: str) -> None:
    # PyPI est définitif. Republier un numéro déjà pris fait échouer le job
    # d'upload, après que le tag et la Release ont été créés.
    try:
        with urllib.request.urlopen(
            "https://pypi.org/pypi/dsoxlab/json", timeout=5
        ) as reponse:
            publiees = set(json.loads(reponse.read().decode("utf-8"))["releases"])
    except (urllib.error.URLError, OSError, ValueError, KeyError):
        r.note(
            "PyPI injoignable",
            "Contrôle sauté. Vérifie à la main que la version n'est pas déjà "
            "publiée : un numéro consommé ne se réutilise jamais.",
        )
        return
    if version in publiees:
        r.ko(
            f"La version {version} est DÉJÀ publiée sur PyPI",
            "Choisis le numéro suivant. PyPI refusera l'upload, et le tag "
            "comme la Release auront déjà été créés.",
        )
    else:
        r.ok(f"La version {version} est libre sur PyPI")


#: Ce qu'on répond quand l'état de la CI n'a pas pu être lu.
#:
#: « Je ne sais pas si elle est verte » est **indiscernable**, pour la décision
#: à prendre, de « elle ne l'est pas encore » : dans les deux cas on ne doit pas
#: taguer, puisque PyPI est définitif. C'était pourtant une simple note, qui
#: n'empêche rien — le script a donc annoncé « Tout est bon » le 2026-08-24
#: alors que la CI de la 0.1.67 tournait encore, faute d'avoir pu joindre `gh`.
#: Un garde-fou qui, ne pouvant mesurer, conclut au vert est exactement l'échec
#: muet que ce dépôt combat partout ailleurs.
#: L'événement des runs que GitHub déclenche pour son propre compte
#: (« Dependabot Updates », « Dependency Graph »). Ils ne construisent pas le
#: commit, donc leur résultat n'entre pas dans le verdict de la CI.
_EVENEMENT_INFRA = "dynamic"

_SANS_GH = (
    "Vérifie l'état de la CI à la main, puis relance. Si `gh` n'est pas "
    "disponible ici, relance avec --ci-verifiee une fois que tu l'as vue verte : "
    "le drapeau dit que c'est toi qui l'affirmes."
)


#: Versions décrites au CHANGELOG qui ne seront jamais sur PyPI, et pourquoi.
#:
#: L'exemption est nominative, comme celle des chemins absents de
#: `generer-doc.py` : une dispense globale rouvrirait la porte que ce contrôle
#: existe pour fermer, puisque n'importe quelle version enjambée passerait
#: ensuite inaperçue.
VERSIONS_JAMAIS_PUBLIEES = {
    "0.1.25": (
        "le tag v0.1.25 a été posé sur un commit portant déjà le bump 0.1.26 : "
        "PyPI n'a jamais reçu de 0.1.25, et tout ce qu'elle annonçait est dans "
        "la 0.1.26. Voir la note en tête de cette section du CHANGELOG."
    ),
}


def _verifier_versions_annoncees(r: Rapport, version_courante: str) -> None:
    """Toute version décrite au CHANGELOG est-elle installable ?

    Le contrôle qui manquait, et le défaut s'est produit deux fois le
    2026-08-24 : la 0.1.64 puis la 0.1.68 ont été fusionnées sur main, décrites
    au CHANGELOG, et jamais taguées. Personne ne l'a vu, parce que rien ne
    regardait en arrière : les autres contrôles disent si le PROCHAIN tag peut
    être posé, aucun ne demandait si le précédent l'avait été.

    Une version enjambée ne se rattrape pas : la suivante prend sa place, et ce
    que la première annonçait n'est jamais parti chez personne.

    Le contrôle porte sur l'index PyPI et non sur les tags git, parce que c'est
    la question qui compte — la 0.1.26 est installable alors qu'aucun tag ne la
    porte, ayant été publiée sous celui de la 0.1.25.
    """
    chemin = RACINE / "CHANGELOG.md"
    try:
        contenu = chemin.read_text(encoding="utf-8")
    except OSError:
        r.note("CHANGELOG.md illisible", "Contrôle des versions annoncées sauté.")
        return

    annoncees = re.findall(r"^## \[(\d+\.\d+\.\d+)\]", contenu, re.MULTILINE)
    if not annoncees:
        # Garde-fou : une liste vide vaudrait feu vert sans rien avoir mesuré.
        r.ko(
            "Aucune version trouvée dans CHANGELOG.md",
            "Le contrôle des versions annoncées ne mesure plus rien : "
            "vérifie le format des titres de section.",
        )
        return

    index = _index_simple()
    if index is None:
        r.note("Index PyPI injoignable",
               "Contrôle des versions annoncées sauté.")
        return

    # La version courante est celle qu'on s'apprête à publier : normal qu'elle
    # manque encore.
    absentes = [v for v in annoncees
                if v != version_courante
                and v not in VERSIONS_JAMAIS_PUBLIEES
                and f"dsoxlab-{v}" not in index]
    if absentes:
        r.ko(
            f"{len(absentes)} version(s) annoncée(s) mais jamais publiée(s) : "
            + ", ".join(absentes[:5]),
            "Elles sont décrites au CHANGELOG et absentes de PyPI. Tague-les "
            "avant de continuer, ou dis dans le CHANGELOG pourquoi elles ne "
            "sont jamais parties.",
        )
        return
    revenues = [v for v in VERSIONS_JAMAIS_PUBLIEES if f"dsoxlab-{v}" in index]
    if revenues:
        # L'autre bout de l'exemption : le jour où l'une d'elles est publiée,
        # la dispense devient fausse et doit disparaître.
        r.note(
            f"Exemption caduque : {', '.join(revenues)} est sur PyPI",
            "Retire-la de VERSIONS_JAMAIS_PUBLIEES dans ce script.",
        )
    r.ok(f"Les {len(annoncees)} versions annoncées sont publiées")


def _verifier_ci(r: Rapport, *, ci_verifiee: bool = False) -> None:
    # RELEASING demande d'attendre une CI verte : le tag construit depuis ce
    # commit, et PyPI ne se rattrape pas.
    sha = git("rev-parse", "HEAD")
    # `check=False` ne couvre QUE le code de retour : un `gh` absent du PATH
    # lève FileNotFoundError, et le script mourait alors sur un traceback au
    # lieu de rendre son rapport. Le commentaire affirmait pourtant que le cas
    # était prévu — il ne l'était que pour un gh présent mais non authentifié.
    try:
        sortie = subprocess.run(
            ["gh", "run", "list", "--commit", sha,
             "--json", "conclusion,name,status,event"],
            cwd=RACINE, capture_output=True, text=True, check=False,
        )
    except OSError:
        if ci_verifiee:
            r.note("CI déclarée verte à la main", "gh introuvable ; --ci-verifiee.")
        else:
            r.attendre("gh introuvable, état de la CI inconnu", _SANS_GH)
        return

    if sortie.returncode != 0 or not sortie.stdout.strip():
        if ci_verifiee:
            r.note("CI déclarée verte à la main", "gh indisponible ; --ci-verifiee.")
        else:
            r.attendre("État de la CI inconnu", _SANS_GH)
        return
    try:
        runs = json.loads(sortie.stdout)
    except ValueError:
        if ci_verifiee:
            r.note("CI déclarée verte à la main", "réponse de gh illisible ; --ci-verifiee.")
        else:
            r.attendre("État de la CI illisible", _SANS_GH)
        return
    # Tous les runs d'un commit ne l'éprouvent pas. GitHub en déclenche pour
    # son propre compte sous l'événement `dynamic` : « Dependabot Updates »,
    # « Dependency Graph ». Ils tentent une mise à jour de dépendance, ils ne
    # construisent ni ne testent ce commit, et leur échec ne dit rien de lui.
    # Mesuré sur 2dffd98 : « uv in /. - Update » en échec faisait annoncer une
    # CI rouge alors que les neuf workflows de `push` étaient verts, et ce
    # script refusait donc un tag sain. Un contrôle qui se trompe de sujet
    # coûte plus cher que l'absence de contrôle : on finit par passer outre,
    # et le jour où il a raison, personne ne l'écoute.
    # ZERO RUN N EST PAS UNE CI VERTE. Une liste vide rend un `stdout` à « [] »,
    # donc non vide : aucune des branches « état inconnu » ci-dessus ne s'ouvre,
    # et ce contrôle concluait alors au vert sur un commit QUE RIEN N A JAMAIS
    # CONSTRUIT. Mesuré le 2026-11-10 avant le tag v0.8.2 : lancé depuis une
    # branche non fusionnée, où la CI ne tourne jamais, le script annonçait
    # « CI verte sur ce commit ».
    #
    # C'est la faute que ce dépôt refuse partout ailleurs : `doctor` a un code
    # de sortie à lui (10) pour « n'a pas pu être mesuré », précisément pour ne
    # jamais peindre en vert ce qu'il ignore. Ici le verdict décide d'un TAG, et
    # une version publiée sur PyPI ne se reprend pas.
    if not runs:
        if ci_verifiee:
            r.note("CI déclarée verte à la main", "aucun run sur ce commit ; --ci-verifiee.")
        else:
            r.attendre(
                "Aucun run de CI sur ce commit",
                "Rien n'a construit ce commit. La CI ne tourne que sur `main` et "
                "sur les pull requests : fusionne d'abord, puis relance ce "
                "contrôle. `gh run list --commit <sha>` exige le SHA COMPLET.",
            )
        return

    eprouvants = [x for x in runs if x.get("event") != _EVENEMENT_INFRA]
    ecartes = [
        x["name"] for x in runs
        if x.get("event") == _EVENEMENT_INFRA and x.get("conclusion") == "failure"
    ]
    en_cours = [x["name"] for x in eprouvants if x.get("status") != "completed"]
    echoues = [
        x["name"] for x in eprouvants
        if x.get("status") == "completed" and x.get("conclusion") not in
        (None, "success", "skipped", "neutral")
    ]
    if ecartes:
        # Écarté du verdict, pas du rapport : une mise à jour de dépendance
        # qui échoue reste à regarder, simplement pas avant de taguer.
        r.note(
            f"Hors verdict, {len(ecartes)} run(s) d'automatisation GitHub en "
            f"échec : {', '.join(sorted(set(ecartes)))}",
            "Ils ne construisent pas ce commit. À traiter à part.",
        )
    if echoues:
        r.ko(
            f"CI en échec sur ce commit : {', '.join(sorted(set(echoues)))}",
            "Corrige avant de taguer : le tag publie ce commit tel quel.",
        )
    elif en_cours:
        r.attendre(
            f"CI encore en cours : {', '.join(sorted(set(en_cours)))}",
            "Attends la fin, puis relance ce contrôle. PyPI est définitif.",
        )
    else:
        r.ok("CI verte sur ce commit")


# ── après le tag : la version est-elle réellement arrivée ? ──────────────────

def dossier_livraison() -> Path:
    """Où `scripts/e2e-livraison.py` dépose ses verdicts, sur cette machine."""
    import os

    etat = os.environ.get("XDG_STATE_HOME") or str(Path.home() / ".local" / "state")
    return Path(etat) / "dsoxlab" / "livraison"


def _verifier_livraison(r: Rapport, version: str, commit: str | None = None) -> None:
    """Le test de livraison a-t-il été joué, vert, sur le commit à taguer ?

    La CI ne provisionne rien : les défauts des 0.11.x (ansible-playbook puis
    ansible-galaxy absents du PATH, FQDN doublé, provision rejoué en échec)
    ont tous été trouvés après la publication. Le test de livraison joue toutes
    les commandes, machines comprises ; ce contrôle refuse un tag qu'il n'a
    pas couvert. Un verdict d'un autre commit ne compte pas : il parlerait
    d'un autre code.
    """
    chemin = dossier_livraison() / f"verdict-{version}.json"
    rejouer = "Lance « python3 scripts/e2e-livraison.py » sur ce commit."
    if not chemin.is_file():
        r.ko(f"aucun test de livraison pour la version {version}", rejouer)
        return
    try:
        verdict = json.loads(chemin.read_text(encoding="utf-8"))
    except ValueError:
        r.ko("le verdict du test de livraison est illisible", rejouer)
        return
    tete = commit or git("rev-parse", "HEAD")
    if verdict.get("commit") != tete:
        r.ko(
            f"le test de livraison porte sur {str(verdict.get('commit'))[:12]}, "
            f"pas sur {tete[:12]}",
            rejouer,
        )
        return
    raisons = []
    if not verdict.get("arbre_propre"):
        raisons.append("arbre modifié pendant le test")
    if not verdict.get("providers"):
        raisons.append("aucune machine jouée")
    raisons += [f"en échec : {nom}" for nom in verdict.get("echecs") or []]
    raisons += [f"non jouée : {nom}" for nom in verdict.get("commandes_non_jouees") or []]
    if raisons or not verdict.get("ok"):
        r.ko(
            "le test de livraison n'est pas vert",
            "; ".join(raisons[:6] or ["verdict négatif"]) + f". Journal : {verdict.get('journal')}",
        )
        return
    r.ok(
        "test de livraison vert sur ce commit",
        f"({len(verdict.get('etapes') or [])} étapes, providers "
        f"{', '.join(verdict.get('providers') or [])}, {verdict.get('date')})",
    )


def _index_simple() -> str | None:
    """Le contenu de l'index simple de PyPI, ou None s'il est injoignable.

    C'est CET index que lisent pip et uv pour résoudre une version, et lui seul
    fait foi. L'API JSON et la page projet peuvent répondre avant lui.
    """
    try:
        with urllib.request.urlopen(
            "https://pypi.org/simple/dsoxlab/", timeout=10
        ) as reponse:
            return reponse.read().decode("utf-8", "replace")
    except (urllib.error.URLError, OSError):
        return None


def _verifier_installable(r: Rapport, version: str) -> None:
    """La version est-elle visible là où un installateur la cherche ?

    Mesuré sur la 0.1.42 : la page projet et l'API JSON répondaient 200 alors
    que l'index simple ne la listait pas encore, et `uv tool install` posait
    donc la version précédente sans broncher.
    """
    index = _index_simple()
    if index is None:
        r.note(
            "Index PyPI injoignable",
            "Contrôle sauté. Vérifie à la main : "
            "curl -s https://pypi.org/simple/dsoxlab/ | grep " + version,
        )
        return

    if f"dsoxlab-{version}" in index:
        r.ok(f"La version {version} est servie par l'index PyPI")
        return

    # L'API JSON répond-elle déjà ? La distinction dit s'il faut attendre ou
    # s'inquiéter : connue de l'API mais absente de l'index, c'est la
    # propagation ; inconnue des deux, l'upload n'a pas eu lieu.
    try:
        with urllib.request.urlopen(
            f"https://pypi.org/pypi/dsoxlab/{version}/json", timeout=10
        ) as reponse:
            connue = reponse.status == 200
    except (urllib.error.URLError, OSError):
        connue = False

    if connue:
        r.attendre(
            f"La version {version} est publiée mais pas encore servie",
            "L'index simple n'a pas fini de propager. Attends une minute puis "
            "relance. N'annonce pas la publication tant que ce contrôle est "
            "orange : un utilisateur qui installe maintenant aura la version "
            "précédente.",
        )
    else:
        r.ko(
            f"La version {version} est absente de PyPI",
            "Le workflow Release a-t-il vraiment publié ? Regarde le job "
            "« Publish to PyPI » : un job vert peut avoir sauté l'upload.",
        )


def _verifier_release_github(r: Rapport, tag: str) -> None:
    """La Release GitHub porte les artefacts et la provenance."""
    # check=False : « aucune Release pour ce tag » se dit par un code retour,
    # et c'est précisément le constat que ce contrôle doit rapporter.
    sortie = subprocess.run(
        ["gh", "release", "view", tag, "--json", "tagName,assets"],
        cwd=RACINE, capture_output=True, text=True, check=False,
    )
    if sortie.returncode != 0:
        r.ko(
            f"Aucune Release GitHub pour {tag}",
            "Le workflow Release ne part que sur push de tag. Vérifie qu'il a "
            "tourné : gh run list --workflow Release",
        )
        return
    try:
        assets = json.loads(sortie.stdout).get("assets", [])
    except ValueError:
        r.note("Release GitHub illisible", "Vérifie à la main.")
        return
    noms = [a.get("name", "") for a in assets]
    manquants = [
        quoi for quoi, motif in (
            ("le wheel", ".whl"),
            ("la tarball", ".tar.gz"),
            ("la provenance", "intoto"),
        )
        if not any(motif in n for n in noms)
    ]
    if manquants:
        r.ko(
            f"Release {tag} incomplète : il manque {', '.join(manquants)}",
            f"Artefacts présents : {', '.join(noms) or 'aucun'}",
        )
    else:
        r.ok(f"Release GitHub {tag} complète", f"({len(noms)} artefacts)")


def _verifier_tag_pousse(r: Rapport, tag: str) -> None:
    sortie = git("ls-remote", "--tags", "origin", f"refs/tags/{tag}")
    if tag in sortie:
        r.ok(f"Le tag {tag} est sur origin")
    else:
        r.ko(
            f"Le tag {tag} n'est pas sur origin",
            f"git push origin {tag} : sans push, aucun workflow ne part.",
        )


def controler_publication(version: str, tag: str) -> int:
    """Le pendant d'après le tag : la release est-elle réellement livrée ?"""
    print(f"\n{GRAS}Contrôle après publication de {tag}{RAZ}\n")
    r = Rapport()
    _verifier_tag_pousse(r, tag)
    _verifier_release_github(r, tag)
    _verifier_installable(r, version)

    print()
    if r.echecs:
        print(f"{ROUGE}{GRAS}{len(r.echecs)} contrôle(s) en échec.{RAZ} "
              "La publication n'est pas terminée.\n")
        return 1
    if r.attentes:
        print(f"{JAUNE}{GRAS}Publié, mais pas encore servi.{RAZ} "
              "Relance dans une minute.\n")
        return 2
    print(f"{VERT}{GRAS}La version {version} est livrée.{RAZ}\n")
    print("    Pour l'installer, pense au cache : "
          "uv tool install --force --refresh dsoxlab\n")
    return 0


def main() -> int:
    version = version_empaquetee()
    if version is None:
        print(f"{ROUGE}pyproject.toml ne déclare aucune version.{RAZ}")
        return 1
    drapeaux = {"--publiee", "--ci-verifiee"}
    arguments = [a for a in sys.argv[1:] if a not in drapeaux]
    tag = arguments[0] if arguments else f"v{version}"
    ci_verifiee = "--ci-verifiee" in sys.argv

    if "--publiee" in sys.argv:
        # La version à chercher sur PyPI est celle du tag qu'on vérifie, pas
        # celle qu'on empaquette aujourd'hui. Les deux divergent dès qu'une
        # autre version a été fusionnée depuis : `--publiee v0.1.65` sur un
        # dépôt passé à 0.1.66 annonçait « la version 0.1.66 est absente de
        # PyPI », un verdict faux sur une version pourtant bien livrée. Un
        # contrôle d'après-publication qui parle d'autre chose que du tag qu'on
        # lui donne ne contrôle rien.
        publiee = arguments[0].lstrip("v") if arguments else version
        return controler_publication(publiee, tag)

    print(f"\n{GRAS}Contrôle avant tag {tag}{RAZ}\n")
    r = Rapport()
    _verifier_arbre(r)
    _verifier_branche(r)
    _verifier_tag(r, tag, version)
    _verifier_changelog(r, version)
    _verifier_lock(r, version)
    _verifier_pypi(r, version)
    _verifier_versions_annoncees(r, version)
    _verifier_ci(r, ci_verifiee=ci_verifiee)
    _verifier_livraison(r, version)

    print()
    if r.echecs:
        print(f"{ROUGE}{GRAS}{len(r.echecs)} contrôle(s) en échec.{RAZ} "
              "Ne pose pas le tag.\n")
        return 1
    if r.attentes:
        print(f"{JAUNE}{GRAS}Rien n'est faux, mais il est trop tôt.{RAZ} "
              "Attends puis relance ce contrôle.\n")
        return 2
    print(f"{VERT}{GRAS}Tout est bon.{RAZ} Pose le tag :\n")
    print(f'    git tag -a {tag} -m "{tag}" && git push origin {tag}\n')
    return 0


if __name__ == "__main__":
    sys.exit(main())
