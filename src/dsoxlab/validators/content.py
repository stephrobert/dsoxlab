"""Contrôles de contenu : liens internes, doc_url, solutions chiffrées.

`validate_structure` répond à « les fichiers du contrat sont-ils là ? ». Ces
contrôles-ci répondent à « ce qu'ils contiennent tient-il debout ? ». Trois
dérives silencieuses, qu'aucun test fonctionnel n'attrape parce qu'elles ne
cassent pas l'exécution d'un lab, seulement l'expérience de l'apprenant :

- **un lien interne mort** ne casse que la navigation. Le dépôt Ansible en
  comptait 150 le jour où le contrôle y a été écrit ;
- **un `doc_url` mort** envoie l'apprenant vers une page disparue, alors que le
  contrat exige ce champ précisément pour le renvoyer au guide ;
- **une solution en clair** est irrattrapable : git la garde pour toujours, et
  le lab est gâché pour quiconque lit le dépôt.

Ces trois contrôles étaient écrits à la main dans chaque dépôt de labs. Ils
vivent ici pour que tout dépôt en bénéficie sans les recopier.

Rien ici n'est spécifique à un domaine : on ne lit que le contrat déclaratif et
l'arborescence.

Et rien n'y compose de phrase : chaque anomalie porte une clé i18n et ses
paramètres, que ``validate-structure`` rend dans la langue de l'auteur.
"""

from __future__ import annotations

import email.message
import email.utils
import re
import time
import urllib.error
import urllib.request
import uuid
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from .. import __version__
from ..models.lab import LabDefinition

#: `[libellé](cible)` où la cible est relative. Les URL absolues relèvent du
#: contrôle des doc_url, pas de celui-ci.
_LIEN_RELATIF = re.compile(r"\[[^\]]*\]\((\.\.?/[^)]+)\)")

#: En-tête que `ansible-vault` écrit en première ligne d'un fichier chiffré.
#: Le vérifier vaut mieux que faire confiance à l'auteur.
_ENTETE_VAULT = "$ANSIBLE_VAULT"

#: Ce qui, dans un répertoire de solutions, n'a pas à être chiffré : ce qui est
#: écrit POUR ÊTRE LU. C'est une liste d'exclusion, et c'est le point : elle
#: remplace la liste blanche d'extensions qui l'a précédée (`.yaml`, `.yml`,
#: `.sh`, `.py`, `.bash`, `.txt`), sous laquelle un `Dockerfile`, un `.tf`, un
#: `Makefile` ou un `.json` de solution passaient en silence. Une liste blanche
#: de langages est toujours en retard sur ce que les labs emploient, et le
#: contrôle concluait alors au vert sans avoir regardé ces fichiers. Mesuré sur
#: les 22 catalogues du 2026-10-19 : un `solution/Dockerfile` échappait ainsi au
#: contrôle dans un catalogue qui ne déclare pas ses solutions en clair.
_EXTENSIONS_FAITES_POUR_ETRE_LUES = {".md", ".rst", ".adoc"}

_TIMEOUT_HTTP = 10.0

#: Les règles de consultation que le site applique aux outils dsoxlab. Son
#: pare-feu laisse passer sans condition un user-agent qui contient
#: `doc-url-check` en HEAD, et le bloque dans toute autre méthode. Le
#: user-agent nomme l'outil, sa version et la page qui le décrit, jamais un
#: navigateur : l'exploitant du site doit savoir à qui il a affaire.
USER_AGENT = (
    f"dsoxlab-doc-url-check/{__version__} "
    "(+https://www.stephane-robert.info/docs/dsoxlab/)"
)
_ENTETES = {"User-Agent": USER_AGENT}

#: Au plus 150 URL par exécution : au-delà, le site signale l'outil. Une URL
#: de plus n'est pas interrogée, elle est listée comme non vérifiée.
PLAFOND_URLS = 150

#: Au plus 5 requêtes par seconde, une à la fois.
DEBIT_MAX = 5.0

#: Attente maximale qu'on accepte d'un `Retry-After`. Au-delà, on s'arrête :
#: un contrôle de lien n'a pas à bloquer une CI pendant une heure.
_RETRY_AFTER_MAX = 60.0

#: Les issues qui ne disent rien du lab : le contrôle n'a pas pu lire la page
#: normalement. Elles sont listées à part et ne font pas échouer la validation.
CLES_NON_VERIFIEES = frozenset({
    "content_doc_url_unreachable",
    "content_doc_url_blocked",
    "content_doc_url_rate_limited",
    "content_doc_url_head_refused",
    "content_doc_url_not_checked",
})


class _Cadence:
    """Espace les requêtes d'au moins ``1 / debit`` seconde."""

    def __init__(self, debit: float) -> None:
        self._intervalle = 1.0 / debit if debit > 0 else 0.0
        self._derniere: float | None = None

    def attendre(self) -> None:
        if self._derniere is not None:
            reste = self._intervalle - (time.monotonic() - self._derniere)
            if reste > 0:
                time.sleep(reste)
        self._derniere = time.monotonic()


def _retry_after(
    entetes: email.message.Message | Mapping[str, str] | None,
) -> float | None:
    """La durée demandée par `Retry-After`, en secondes, ou None."""
    if entetes is None:
        return None
    valeur = entetes.get("Retry-After")
    if not valeur:
        return None
    valeur = valeur.strip()
    if valeur.isdigit():
        return float(valeur)
    try:
        date = email.utils.parsedate_to_datetime(valeur)
    except (TypeError, ValueError):
        return None
    return max(0.0, date.timestamp() - time.time())


def _defi_du_pare_feu(code: int, entetes: Mapping[str, str] | None) -> bool:
    """Un 202 porteur de `x-amzn-waf-action: challenge` n'est pas la page."""
    if code != 202 or entetes is None:
        return False
    return (entetes.get("x-amzn-waf-action") or "").lower() == "challenge"


@dataclass
class ContentIssue:
    """Une anomalie de contenu, prête à être traduite.

    Même patron que :class:`~dsoxlab.validators.contract.ContractIssue` : une
    **clé** et des paramètres, jamais une phrase. La sortie de
    ``validate-structure`` est de l'interface, donc elle suit ``DSOXLAB_LANG``.
    """

    path: Path
    key: str
    """Clé i18n du message, présente dans ``strings/en.py`` ET ``strings/fr.py``."""

    params: dict[str, Any] = field(default_factory=dict)
    """Paramètres de substitution du message."""


@dataclass
class ContentReport:
    lab_id: str
    issues: list[ContentIssue] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return len(self.issues) == 0


def _liens_casses(fichier: Path) -> list[str]:
    """Cibles relatives introuvables depuis ce fichier.

    L'ancre (`#section`) est retirée avant le test : elle est résolue par le
    lecteur Markdown, pas par le système de fichiers.
    """
    try:
        contenu = fichier.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return []
    casses = []
    for cible in _LIEN_RELATIF.findall(contenu):
        if not (fichier.parent / cible.split("#")[0]).resolve().exists():
            casses.append(cible)
    return casses


def documents_du_lab(lab: LabDefinition, motif: str) -> list[Path]:
    """Les fichiers du lab qui sont du **contenu d'auteur**, et eux seuls.

    Deux familles sont écartées, pour la même raison : personne ne les a écrites,
    donc personne ne peut les corriger.

    Le **répertoire de travail** d'abord (``runtime.workdir``, souvent
    ``challenge/work``). ``run`` le peuple, ``clean`` le retire, les catalogues le
    gitignorent, et l'outillage du lab y dépose ses caches. Terraform y écrit
    ``.terraform/``, avec le README du provider qu'il vient de télécharger : trois
    labs de ``terraform-training`` sortaient en erreur sur les liens relatifs de
    la documentation de ``dmacvicar/libvirt``, qui pointent vers l'arborescence
    GitHub du provider, absente de l'archive distribuée (issue #238).

    Les **répertoires cachés** ensuite, où qu'ils soient : `.terraform`, `.venv`,
    `.git`. Même raisonnement, et le contrôle des fixtures exempte déjà les
    fichiers cachés pour cette raison.

    Le défaut coûtait plus que trois faux positifs : le verdict dépendait de
    l'**ordre des commandes**. Valider après un `run` accusait trois labs,
    valider après un `clean` les déclarait bons. Un contrôle dont la sortie change
    selon qu'un cache traîne cesse d'être un contrôle, et c'est alors le vrai
    défaut de structure qui passe inaperçu.
    """
    ecartes = {".terraform", ".venv", "node_modules", "vendor"}
    workdir = (lab.runtime.workdir or "").strip("/")
    prefixe = tuple(workdir.split("/")) if workdir else ()

    retenus: list[Path] = []
    for fichier in sorted(lab.path.rglob(motif)):
        parts = fichier.relative_to(lab.path).parts
        if prefixe and parts[: len(prefixe)] == prefixe:
            continue
        if any(p.startswith(".") or p in ecartes for p in parts[:-1]):
            continue
        retenus.append(fichier)
    return retenus


def validate_internal_links(lab: LabDefinition) -> ContentReport:
    """Tout lien relatif d'un Markdown du lab doit pointer sur un fichier."""
    report = ContentReport(lab_id=lab.id)
    for fichier in documents_du_lab(lab, "*.md"):
        casses = _liens_casses(fichier)
        if casses:
            report.issues.append(ContentIssue(
                path=fichier,
                key="content_broken_links",
                params={"count": len(casses), "links": ", ".join(casses)},
            ))
    return report


def _est_binaire(chemin: Path) -> bool:
    """Un octet nul dans les premiers kilo-octets : ce n'est pas du texte.

    Un binaire n'est pas lisible en clair de façon utile, et le chiffrer
    n'apprendrait rien à personne : une image ou une archive posée dans
    `solution/` ne révèle pas la réponse en s'ouvrant dans un éditeur. Un
    fichier illisible rend False, pour que la lecture qui suit le signale
    comme illisible plutôt que de le faire passer pour binaire.
    """
    try:
        with chemin.open("rb") as flux:
            return b"\0" in flux.read(4096)
    except OSError:
        return False


def validate_solutions_encrypted(
    lab: LabDefinition, *solutions_roots: Path
) -> ContentReport:
    """Aucun fichier de solution ne doit être lisible en clair.

    PLUSIEURS RACINES, PARCE QU'IL Y A PLUSIEURS DISPOSITIONS

    Deux conventions coexistent dans la collection : `solution/<chemin du lab>`
    à la racine du dépôt, et `labs/<lab>/solution/` dans le lab. Ce contrôle ne
    regardait que la première, et passait donc au vert sur quatre catalogues
    sans avoir regardé — 71 fichiers en clair invisibles. Un contrôle qui n'a
    pas pu regarder ne conclut jamais au vert.

    Une racine absente n'est pas une faute : un dépôt qui ne tient aucun
    répertoire de solutions a simplement fait un autre choix.

    CE QUE LE CONTRÔLE REGARDE

    Tout fichier texte de ces racines, sauf ce qui est écrit pour être lu
    (`.md` et compagnie). Il tenait auparavant une liste blanche de six
    extensions, sous laquelle un `Dockerfile` de solution n'était même pas
    ouvert : la même faute que celle du paragraphe précédent, un cran plus
    bas.
    """
    report = ContentReport(lab_id=lab.id)
    fichiers = sorted(
        chemin
        for racine in solutions_roots
        if racine.is_dir()
        for chemin in racine.rglob("*")
    )
    for fichier in fichiers:
        if not fichier.is_file():
            continue
        if fichier.suffix.lower() in _EXTENSIONS_FAITES_POUR_ETRE_LUES:
            continue
        if _est_binaire(fichier):
            continue
        try:
            with fichier.open("r", encoding="utf-8", errors="ignore") as flux:
                premiere = flux.readline()
        except OSError as exc:
            report.issues.append(ContentIssue(
                path=fichier,
                key="content_solution_unreadable",
                params={"error": exc},
            ))
            continue
        if not premiere.startswith(_ENTETE_VAULT):
            report.issues.append(ContentIssue(
                path=fichier, key="content_solution_plaintext"
            ))
    return report


def check_doc_url(
    lab: LabDefinition,
    *,
    timeout: float = _TIMEOUT_HTTP,
    essais: int = 3,
    attente: float = 0.5,
    execution: str | None = None,
    cadence: _Cadence | None = None,
) -> ContentIssue | None:
    """Vérifie que le `doc_url` du lab répond. Rend l'anomalie, ou None.

    Séparé des autres contrôles parce qu'il sort sur le réseau : il n'a rien à
    faire dans une validation par défaut, qui doit rester rapide et jouable
    hors ligne.

    Les règles de consultation du site (0.13.11) :

    - **HEAD seulement.** Un GET ne part que sur un 405, et ce repli se
      signale (`content_doc_url_head_refused`) : le site bloque ce
      user-agent dans toute méthode autre que HEAD ;
    - **un 403, ou un 202 de défi du pare-feu**, veut dire « bloqué par la
      protection du site », pas « lien cassé ». Aucune nouvelle tentative ;
    - **un 429** respecte `Retry-After`, sinon attend de plus en plus
      longtemps, trois tentatives au plus ;
    - **une erreur de réseau** se réessaie de même. Mesuré sur la CI de
      `kubernetes-dsoxlab-training` le 2026-09-16 : quatre guides déclarés
      injoignables rendaient 200 depuis un poste.

    Tout autre statut est une réponse du site et n'est jamais réessayé : un
    404 ne devient pas un 200 parce qu'on insiste.
    """
    url = lab.doc_url
    if not url:
        return None
    chemin = lab.path / "lab.yaml"
    schema = urlparse(url).scheme
    if not schema:
        # Deux clés plutôt qu'un « (aucun) » glissé dans le paramètre : ce
        # mot-là serait la seule chose non traduite de la phrase.
        return ContentIssue(path=chemin, key="content_doc_url_no_scheme")
    if schema not in ("http", "https"):
        return ContentIssue(
            path=chemin, key="content_doc_url_scheme", params={"scheme": schema}
        )
    entetes = {**_ENTETES, "X-Dsoxlab-Run": execution or str(uuid.uuid4())}
    rythme = cadence or _Cadence(DEBIT_MAX)

    def _ouvrir(methode: str) -> tuple[int, Mapping[str, str] | None]:
        requete = urllib.request.Request(  # noqa: S310 - schéma vérifié
            url, method=methode, headers=entetes
        )
        rythme.attendre()
        with urllib.request.urlopen(requete, timeout=timeout) as reponse:  # noqa: S310
            return reponse.status, getattr(reponse, "headers", None)

    derniere: Exception | None = None
    limite = False
    pause = 0.0
    for tentative in range(max(1, essais)):
        if tentative:
            time.sleep(pause)
        issue = _tenter(_ouvrir, chemin)
        if not isinstance(issue, _Reessai):
            return issue
        # Attente exponentielle par défaut ; un `Retry-After` la remplace.
        pause = attente * (2 ** tentative)
        limite = limite or issue.limite
        derniere = issue.erreur or derniere
        if issue.pause is not None:
            if issue.pause > _RETRY_AFTER_MAX:
                break
            pause = issue.pause
    if limite and derniere is None:
        return ContentIssue(
            path=chemin, key="content_doc_url_rate_limited", params={"code": 429}
        )
    return ContentIssue(
        path=chemin, key="content_doc_url_unreachable", params={"error": derniere}
    )


@dataclass
class _Reessai:
    """Une tentative sans réponse définitive : on peut recommencer."""

    erreur: Exception | None = None
    limite: bool = False
    pause: float | None = None


def _issue_de_statut(chemin: Path, code: int) -> ContentIssue:
    """Un statut d'erreur : un 403 est un blocage, le reste un défaut de la page."""
    if code == 403:
        return ContentIssue(path=chemin, key="content_doc_url_blocked", params={"code": code})
    return ContentIssue(path=chemin, key="content_doc_url_status", params={"code": code})


def _verdict(
    chemin: Path, code: int, entetes: Mapping[str, str] | None, repli: bool
) -> ContentIssue | None:
    """Ce que dit une réponse reçue, une fois passé le défi éventuel du pare-feu."""
    if _defi_du_pare_feu(code, entetes):
        return ContentIssue(path=chemin, key="content_doc_url_blocked", params={"code": code})
    if not 200 <= code < 400:
        return ContentIssue(path=chemin, key="content_doc_url_status", params={"code": code})
    if repli:
        return ContentIssue(path=chemin, key="content_doc_url_head_refused")
    return None


def _tenter(
    ouvrir: Callable[[str], tuple[int, Mapping[str, str] | None]], chemin: Path
) -> ContentIssue | _Reessai | None:
    """Une tentative : HEAD, et un seul GET si le site répond 405."""
    repli = False
    try:
        code, entetes = ouvrir("HEAD")
    except urllib.error.HTTPError as exc:
        if exc.code == 429:
            return _Reessai(limite=True, pause=_retry_after(exc.headers))
        if exc.code != 405:
            # Un statut est une réponse du site : elle ne changera pas.
            return _issue_de_statut(chemin, exc.code)
        repli = True
        try:
            code, entetes = ouvrir("GET")
        except urllib.error.HTTPError as exc2:
            return _issue_de_statut(chemin, exc2.code)
        except (urllib.error.URLError, OSError) as exc2:
            return _Reessai(erreur=exc2)
    except (urllib.error.URLError, OSError) as exc:
        return _Reessai(erreur=exc)
    return _verdict(chemin, code, entetes, repli)


def check_doc_urls(
    labs: Sequence[LabDefinition], **kwargs: Any
) -> list[tuple[str, str, ContentIssue]]:
    """Contrôle les `doc_url` de plusieurs labs en n'interrogeant chaque URL **qu'une fois**.

    Plusieurs labs jumellent la même leçon, et c'est voulu : une compétence par
    lab, un guide qui en couvre plusieurs. Interroger l'URL une fois par lab
    multiplie donc les requêtes sans rien vérifier de plus. Mesuré sur
    `kubernetes-dsoxlab-training` : **58 requêtes pour 35 URL distinctes**, et
    une page demandée quatre fois dans la même seconde.

    Une exécution porte un seul identifiant (`X-Dsoxlab-Run`), espace ses
    requêtes (5 par seconde au plus, une à la fois) et s'arrête à 150 URL
    distinctes : les suivantes sont listées comme non vérifiées.

    Le résultat est rattaché à chaque lab concerné, donc la sortie ne change
    pas : c'est le nombre de requêtes qui change.
    """
    kwargs.setdefault("execution", str(uuid.uuid4()))
    kwargs.setdefault("cadence", _Cadence(DEBIT_MAX))
    par_url: dict[str, ContentIssue | None] = {}
    resultats: list[tuple[str, str, ContentIssue]] = []
    for lab in labs:
        url = lab.doc_url
        if url not in par_url:
            if url and len(par_url) >= PLAFOND_URLS:
                par_url[url] = ContentIssue(
                    path=lab.path / "lab.yaml",
                    key="content_doc_url_not_checked",
                    params={"max": PLAFOND_URLS},
                )
            else:
                par_url[url] = check_doc_url(lab, **kwargs)
        souci = par_url[url]
        if souci is not None:
            # Le chemin doit désigner CE lab, pas celui qui a payé la requête.
            resultats.append((
                lab.id,
                url,
                ContentIssue(
                    path=lab.path / "lab.yaml",
                    key=souci.key,
                    params=souci.params,
                ),
            ))
    return resultats


#: `### Tâche 3 — … (20 pts)` : un titre de tâche qui annonce ses points.
#: Les `##` (sections d'un examen blanc) totalisent leurs `###` : les compter
#: doublerait la somme, ce qui a produit un faux positif à 200 points.
_TACHE_NOTEE = re.compile(
    r"^###\s.*?\((\d+)\s*(?:pts|points)\)", re.MULTILINE
)

#: L'en-tête annonce le format : « 5 tâches, 100 points, 20 minutes ».
_FORMAT_ANNONCE = re.compile(
    r"(\d+)\s*(?:tâches|taches|tasks)[^.\n]*?(\d+)\s*(?:points|pts)",
    re.IGNORECASE,
)

_TEST_PYTHON = re.compile(r"^def test_", re.MULTILINE)


def _lire(chemin: Path) -> str:
    try:
        return chemin.read_text(encoding="utf-8")
    except OSError:
        return ""


def validate_scoring(lab: LabDefinition) -> ContentReport:
    """Le barème annoncé doit correspondre à la note réellement calculée.

    dsoxlab note **par test** : sur cinq tests, chacun vaut 20 points. Si
    l'énoncé annonce cinq tâches à 20 points mais que le fichier de tests en
    compte six, chaque tâche vaut en réalité 16,7 et le barème affiché ment.
    L'apprenant ne peut pas le deviner, et l'auteur non plus : ajouter une
    vérification à un lab suffit à décaler tout son barème.

    Le contrôle ne s'applique **que** si l'énoncé annonce des points par
    tâche. Un examen blanc qui vérifie plusieurs points par tâche sans
    afficher de barème détaillé fait un autre choix, tout aussi valable.
    """
    report = ContentReport(lab_id=lab.id)
    if not lab.is_exercise:
        # Un lab `validation` n'a pas de barème parce qu'il ne note personne.
        # Exiger que ses tâches totalisent ses points, et que leur nombre
        # colle au nombre de tests, reviendrait à lui imposer la forme d'un
        # exercice qu'il n'est pas.
        return report
    enonce = lab.path / "challenge" / "README.fr.md"
    if not enonce.is_file():
        enonce = lab.path / "challenge" / "README.md"
    tests = lab.path / "challenge" / "tests" / "test_functional.py"
    if not enonce.is_file() or not tests.is_file():
        return report

    texte = _lire(enonce)
    points = [int(x) for x in _TACHE_NOTEE.findall(texte)]
    if not points:
        return report

    nb_tests = len(_TEST_PYTHON.findall(_lire(tests)))
    if nb_tests and nb_tests != len(points):
        report.issues.append(ContentIssue(
            path=enonce,
            key="content_scoring_tasks_vs_tests",
            params={"tasks": len(points), "tests": nb_tests},
        ))

    annonce = _FORMAT_ANNONCE.search(texte)
    if annonce is not None:
        nb_annonce, total_annonce = int(annonce.group(1)), int(annonce.group(2))
        if sum(points) != total_annonce:
            report.issues.append(ContentIssue(
                path=enonce,
                key="content_scoring_points_mismatch",
                params={"total": sum(points), "announced": total_annonce},
            ))
        if len(points) != nb_annonce:
            report.issues.append(ContentIssue(
                path=enonce,
                key="content_scoring_count_mismatch",
                params={"count": len(points), "announced": nb_annonce},
            ))
    return report


def validate_language_parity(lab: LabDefinition) -> ContentReport:
    """Un document traduit dans une seule langue se dégrade en silence.

    Le contrat prévoit `<nom>.fr.md` à côté de `<nom>.md`. Quand seule une
    langue existe, rien ne proteste : l'apprenant de l'autre langue tombe sur
    un contenu absent, ou pire, sur une version périmée que personne ne
    relit.
    """
    report = ContentReport(lab_id=lab.id)
    # Même périmètre que les liens internes : un README de provider déposé dans
    # le répertoire de travail n'a pas à être traduit par l'auteur du lab.
    for francais in documents_du_lab(lab, "*.fr.md"):
        anglais = francais.with_name(francais.name.replace(".fr.md", ".md"))
        if not anglais.is_file():
            report.issues.append(ContentIssue(
                path=francais,
                key="content_missing_english",
                params={"name": anglais.name},
            ))
    return report


def validate_prerequisites(
    lab: LabDefinition, known_ids: set[str]
) -> ContentReport:
    """Les prérequis d'un lab doivent nommer des labs qui existent.

    Un prérequis faux ne se voit nulle part : il n'empêche pas le lab de se
    jouer, il ne casse aucun test, et le catalogue affiche simplement un ordre
    qui ne mène à rien. C'est exactement le genre d'erreur qu'un auteur ne
    découvre jamais — d'où le contrôle ici, au moment où l'on a la liste
    complète des identifiants sous la main.

    Un lab qui se déclare son propre prérequis est signalé au même titre : la
    boucle est plus évidente à lire ici qu'à débusquer dans un parcours.
    """
    report = ContentReport(lab_id=lab.id)
    if not lab.prerequisites:
        return report
    for requis in lab.prerequisites:
        if requis == lab.id:
            report.issues.append(ContentIssue(
                path=lab.path / "lab.yaml",
                key="content_prerequisite_self",
                params={"lab": requis},
            ))
        elif requis not in known_ids:
            report.issues.append(ContentIssue(
                path=lab.path / "lab.yaml",
                key="content_prerequisite_unknown",
                params={"prerequisite": requis},
            ))
    return report


_ID_DE_LAB = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")


def validate_transfer(
    lab: LabDefinition, labs_du_catalogue: dict[str, LabDefinition]
) -> ContentReport:
    """``transfer_of`` doit viser le lab d'origine d'une famille, et lui seul.

    Une variante de transfert est un lab ordinaire qui éprouve la même capacité
    dans un autre contexte. La relation est une flèche d'une variante vers son
    origine : la cible existe, n'est pas la variante elle-même et n'est pas
    elle-même une variante (une famille est un lab d'origine et ses variantes,
    jamais une chaîne). Un lab ``validation`` ne mesure personne et n'entre dans
    aucune famille, ni comme variante ni comme origine.

    Un lien faux ne casse aucun test et ne fait échouer aucun run : le site qui
    lit le catalogue proposerait simplement une variante qui ne mène nulle part.
    """
    report = ContentReport(lab_id=lab.id)
    cible = lab.transfer_of
    if cible is None:
        return report
    chemin = lab.path / "lab.yaml"
    # Les clés restent des littéraux au point d'appel : le test qui relie les
    # validators à la page auteur les lit dans l'arbre syntaxique.
    if not _ID_DE_LAB.fullmatch(cible):
        report.issues.append(ContentIssue(
            path=chemin, key="content_transfer_invalid_id", params={"value": cible}))
    elif cible == lab.id:
        report.issues.append(ContentIssue(
            path=chemin, key="content_transfer_self", params={"lab": cible}))
    else:
        _controler_l_origine(lab, labs_du_catalogue.get(cible), report)
    return report


def _controler_l_origine(
    lab: LabDefinition, origine: LabDefinition | None, report: ContentReport
) -> None:
    """La cible de ``transfer_of``, une fois sa forme et l'auto-référence écartées."""
    chemin = lab.path / "lab.yaml"
    cible = lab.transfer_of or ""
    if origine is None:
        report.issues.append(ContentIssue(
            path=chemin, key="content_transfer_unknown", params={"target": cible}))
    elif origine.transfer_of is not None:
        report.issues.append(ContentIssue(
            path=chemin, key="content_transfer_chain",
            params={"target": cible, "origin": origine.transfer_of}))
    elif "validation" in (lab.lab_type, origine.lab_type):
        concerne = lab.id if lab.lab_type == "validation" else cible
        report.issues.append(ContentIssue(
            path=chemin, key="content_transfer_validation", params={"lab": concerne}))


def validate_targets(lab: LabDefinition, host_names: set[str]) -> ContentReport:
    """Les cibles d'un lab vm doivent exister dans `infra.hosts` du meta.yml.

    Aujourd'hui, un FQDN inconnu ne se voit qu'au moment de jouer le lab :
    l'inventaire lève, sur la machine de l'apprenant, après provisionnement.
    Le défaut est pourtant lisible dans le contrat, donc détectable avant.
    """
    report = ContentReport(lab_id=lab.id)
    if not host_names:
        return report
    for cible in lab.runtime.targets:
        if cible.host and cible.host not in host_names:
            report.issues.append(ContentIssue(
                path=lab.path / "lab.yaml",
                key="content_target_host_unknown",
                params={"target": cible.name, "host": cible.host},
            ))
        for role, hote in (cible.roles or {}).items():
            if hote not in host_names:
                report.issues.append(ContentIssue(
                    path=lab.path / "lab.yaml",
                    key="content_role_host_unknown",
                    params={"role": role, "host": hote},
                ))
    return report


#: Un fichier caché de `fixtures/` n'est pas une fixture pédagogique : un
#: `.gitkeep` y sert à versionner un répertoire vide, et le signaler comme non
#: déclaré serait un faux positif que chaque auteur devrait apprendre à ignorer.
#:
#: Même raisonnement pour ce qu'un OUTIL dépose : un `__pycache__` apparaît dès
#: que l'auteur joue la solution de son propre lab, et il n'est pas caché.
#: Mesuré le 2026-10-16, cela faisait 24 écarts sur `devsecops`, tous des
#: `.pyc`, sur un catalogue par ailleurs irréprochable.
_REPERTOIRES_D_OUTIL = frozenset({"__pycache__", ".pytest_cache", ".ruff_cache"})
_SUFFIXES_D_OUTIL = frozenset({".pyc", ".pyo"})


def _est_un_artefact(relatif: Path) -> bool:
    """Vrai si ce chemin a été écrit par un outil, et non par l'auteur."""
    return (
        any(p.startswith(".") for p in relatif.parts)
        or any(p in _REPERTOIRES_D_OUTIL for p in relatif.parts)
        or relatif.suffix in _SUFFIXES_D_OUTIL
    )


def _fixtures_sur_disque(racine: Path) -> set[str]:
    if not racine.is_dir():
        return set()
    return {
        str(chemin.relative_to(racine))
        for chemin in racine.rglob("*")
        if chemin.is_file() and not _est_un_artefact(chemin.relative_to(racine))
    }


def validate_fixtures(lab: LabDefinition) -> ContentReport:
    """Le répertoire ``fixtures/`` et la déclaration doivent dire la même chose.

    ``ShellRuntime`` itère sur ``runtime.fixtures``, **pas** sur le contenu du
    répertoire. Les deux écarts possibles sont donc des défauts, et aucun ne se
    voyait :

    - **déclarée mais absente du disque** : le fichier ne sera jamais copié ;
    - **présente mais non déclarée** : l'auteur l'a livrée en croyant qu'elle
      suffisait, et ``run`` crée un ``challenge/work`` vide.

    Le second est celui qui a rendu 7 labs injouables le 2026-07-28, tous
    marqués faits — et il se cache d'autant mieux que les outils de vérification
    des corrigés copient, eux, le répertoire entier : la solution passe au vert
    pendant que le parcours apprenant est cassé.
    """
    report = ContentReport(lab_id=lab.id)
    if lab.runtime.type.value != "shell":
        return report

    racine = lab.path / "fixtures"
    sur_disque = _fixtures_sur_disque(racine)
    declarees: set[str] = set()

    for rel in lab.runtime.fixtures:
        chemin = Path(rel)
        if chemin.is_absolute() or ".." in chemin.parts:
            # Refusé à l'exécution : une fixture ne sort jamais du workdir.
            report.issues.append(ContentIssue(
                path=lab.path / "lab.yaml",
                key="content_fixture_escapes",
                params={"fixture": rel},
            ))
            continue
        declarees.add(str(chemin))
        if not (racine / chemin).is_file():
            report.issues.append(ContentIssue(
                path=lab.path / "lab.yaml",
                key="content_fixture_missing",
                params={"fixture": rel},
            ))

    for orpheline in sorted(sur_disque - declarees):
        report.issues.append(ContentIssue(
            path=racine / orpheline,
            key="content_fixture_undeclared",
            params={"fixture": orpheline},
        ))
    return report
