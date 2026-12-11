"""L'état d'un lab, calculé à un seul endroit.

« Où en suis-je ? » n'avait pas de réponse dans l'outil. L'état existait, mais
éparpillé : le contexte actif dans un JSON, la note dans une base SQLite, le
répertoire de travail sur le disque, les conteneurs chez Docker. Chaque commande
en reconstituait un morceau à sa façon, donc aucune ne pouvait répondre.

Cinq états, et une seule fonction qui les calcule :

    non commencé ──run──▶ prêt ──travail──▶ en cours ──note──▶ validé
                             │                  │                │
                             └──────────────────┴────────────────┘
                                    dépendance tombée
                                            ▼
                                        dégradé

``dégradé`` n'est pas une étape du parcours mais un constat qui se superpose : un
service déclaré qui ne tourne plus rend le lab injouable, quel que soit
l'avancement. Il prime donc sur les autres, parce que c'est la seule information
qui appelle un geste immédiat.

**Le jeton et le libellé sont séparés**, comme pour ``doctor`` : ``state`` est
stable et se lit sans traduire, ``label`` est traduit et se lit avec les yeux.
Une intégration qui filtre sur « validé » ne doit pas dépendre de la langue de
qui a lancé la commande.
"""

from __future__ import annotations

import hashlib
import shutil
from dataclasses import dataclass
from pathlib import Path

from ..config import xdg_state_home
from ..i18n import _
from ..locking import lock_identity
from ..models.lab import LabDefinition
from ..models.runtime import RuntimeType
from ..sessions import store

#: Rien n'a encore été préparé pour ce lab.
NOT_STARTED = "not_started"
#: L'environnement est prêt, et rien n'y a été touché.
READY = "ready"
#: Le travail a commencé : le répertoire de travail diffère de ce que `run` y a posé.
IN_PROGRESS = "in_progress"
#: Une tentative a réussi : tous ses tests, ou le seuil d'une épreuve.
VALIDATED = "validated"
#: Une note existe, mais aucune tentative n'a encore réussi (issue #444).
ATTEMPTED = "attempted"
#: Une dépendance déclarée est tombée : le lab est injouable en l'état.
DEGRADED = "degraded"


@dataclass(frozen=True)
class LabState:
    """L'état d'un lab, et de quoi le dire à un humain comme à un programme."""

    lab_id: str
    state: str
    label: str
    detail: str
    best_score: int | None = None
    max_score: int | None = None


def _empreintes_dir(root: Path) -> Path:
    """Où les empreintes de départ sont retenues.

    Sous ``XDG_STATE_HOME`` et non dans le lab : c'est un état recalculable,
    dont la perte coûte au pire un état affiché « prêt » là où le travail avait
    commencé. L'écrire dans le catalogue le ferait apparaître dans un
    ``git status``, ou pire, dans un commit d'apprenant.
    """
    return xdg_state_home() / "dsoxlab" / lock_identity(root) / "labs"


def _empreinte_workdir(workdir: Path) -> str:
    """Empreinte du contenu d'un répertoire de travail.

    Les chemins **et** le contenu : renommer un fichier est un travail, en vider
    un aussi. Les mtimes en sont exclus à dessein, une copie ou un `touch` ne
    devant pas passer pour du travail.
    """
    digest = hashlib.sha256()
    if not workdir.is_dir():
        return ""
    for chemin in sorted(workdir.rglob("*")):
        relatif = chemin.relative_to(workdir).as_posix()
        digest.update(relatif.encode("utf-8"))
        if chemin.is_file():
            try:
                digest.update(chemin.read_bytes())
            except OSError:
                # Un fichier illisible reste une différence observable : on note
                # son chemin, déjà pris en compte, et on continue.
                continue
    return digest.hexdigest()


#: Marque posée pour un lab dont le travail n'est pas observable localement.
_PREPARE = "prepare"


def enregistrer_depart(root: Path, lab: LabDefinition) -> None:
    """Retient le point de départ au moment où `run` vient de préparer le lab.

    Sans lui, « en cours » serait indistinguable de « prêt » : un répertoire de
    travail existe dès que `run` l'a créé, qu'on y ait touché ou non.

    Pour un lab ``shell``, ce point de départ est l'empreinte du travail. Pour un
    lab ``vm``, le travail se fait sur la machine et aucune empreinte locale ne
    le verrait : on retient alors une simple marque, qui dit que la préparation
    a eu lieu et rien de plus.
    """
    if lab.runtime.type is RuntimeType.SHELL:
        workdir = (lab.path / lab.runtime.workdir).resolve()
        contenu = _empreinte_workdir(workdir)
    else:
        contenu = _PREPARE
    fichier = _empreintes_dir(root) / f"{lab.id}.sha256"
    fichier.parent.mkdir(parents=True, exist_ok=True)
    fichier.write_text(contenu + "\n", encoding="utf-8")
    # Un lab relancé n'est plus un lab nettoyé : `check` peut de nouveau le
    # noter.
    (_empreintes_dir(root) / f"{lab.id}{_NETTOYE}").unlink(missing_ok=True)


def repertoire_etat(root: Path, lab_id: str) -> Path:
    """Le répertoire d'état propre à un lab, hors de son répertoire de travail.

    La préparation d'un lab ``shell`` (``setup.yaml``) y range ce que le
    harnais doit connaître sans le mettre sous les yeux de l'apprenant :
    l'incident tiré, les identifiants de référence. ``check`` l'exporte aux
    tests sous ``LAB_STATE_DIR``. Ce n'est pas un secret, la machine est celle
    de l'apprenant : c'est une séparation, comme les tests eux-mêmes.

    Il voisine les empreintes ``<lab>.sha256`` sans les heurter : un
    répertoire au nom du lab, pas un fichier.
    """
    return _empreintes_dir(root) / lab_id


def _depart_connu(root: Path, lab_id: str) -> str | None:
    fichier = _empreintes_dir(root) / f"{lab_id}.sha256"
    try:
        return fichier.read_text(encoding="utf-8").strip() or None
    except OSError:
        return None


def oublier_depart(root: Path, lab_id: str) -> None:
    """Efface le point de départ, quand `clean` ou `reset` défait la préparation."""
    fichier = _empreintes_dir(root) / f"{lab_id}.sha256"
    try:
        fichier.unlink()
    except OSError:
        return


#: Suffixe de la marque posée par `clean`, à côté de l'empreinte de départ.
_NETTOYE = ".nettoye"


def marquer_nettoye(root: Path, lab_id: str) -> None:
    """Retient que `clean` a défait ce lab, jusqu'au prochain `run`.

    `clean` remet la machine dans l'état dont les AUTRES labs ont besoin. Cet
    état peut ressembler à la solution : le nettoyage de `k8s-installer-kubectl`
    réinstalle le kubectl du socle, en 1.37, dans `/usr/local/bin`, avec sa
    complétion, soit cinq des six exigences du challenge. Un `check` joué juste
    après notait 83/100 un travail que personne n'avait fait (relevé par
    Stéphane le 2026-11-19). Les tests lisent l'état de la machine et ne peuvent
    pas savoir qui l'a posé : c'est donc au moteur de dire qu'après `clean`, il
    n'y a plus rien à noter.

    Une marque explicite, et non l'absence d'empreinte de départ : un lab lancé
    avant cette version n'a pas d'empreinte, et il doit rester notable.
    """
    oublier_depart(root, lab_id)
    marque = _empreintes_dir(root) / f"{lab_id}{_NETTOYE}"
    marque.parent.mkdir(parents=True, exist_ok=True)
    marque.write_text("clean\n", encoding="utf-8")


def est_nettoye(root: Path, lab_id: str) -> bool:
    """Vrai si `clean` a défait ce lab et qu'aucun `run` ne l'a relancé depuis."""
    return (_empreintes_dir(root) / f"{lab_id}{_NETTOYE}").is_file()


#: Docker n'est pas installé sur cette machine.
MOTEUR_ABSENT = "absent"
#: Le client docker est là, mais le moteur ne répond pas.
MOTEUR_MUET = "muet"


def _moteur_indisponible() -> str | None:
    """Pourquoi les services ne peuvent pas être observés, ou ``None`` s'ils le peuvent.

    Les deux causes appellent des gestes différents — installer Docker, ou
    démarrer son démon et vérifier que le compte peut lui parler — donc elles se
    distinguent. Elles ne se distinguaient pas : un ``docker_available()`` faux
    valait « rien à signaler », si bien qu'un lab dont le démon venait de tomber
    s'affichait ``ready``. Voir docs/decisions/0010-degraded-lab-when-engine-unreachable.md
    """
    from ..runtimes import services as svc

    if shutil.which("docker") is None:
        return MOTEUR_ABSENT
    if not svc.docker_available():
        return MOTEUR_MUET
    return None


def _services_degrades(lab: LabDefinition, repo_id: str) -> list[str]:
    """Les services déclarés qui ne tournent plus.

    On n'interroge Docker que si le lab en déclare : un catalogue sans service
    ne doit pas payer un appel, ni virer au rouge parce que Docker est absent
    d'une machine qui n'en a pas besoin.

    Le moteur injoignable est traité **en amont**, par ``calculer`` : ici, on
    sait déjà qu'il répond, et la liste ne parle que des conteneurs.
    """
    if not lab.runtime.services:
        return []
    from ..runtimes import services as svc

    tombes: list[str] = []
    for service in lab.runtime.services:
        etat = svc.status(service, repo_id)
        # `absent` n'est pas une dégradation : le lab n'a simplement pas été
        # démarré. C'est un service qui a existé puis s'est arrêté qui l'est.
        if etat.detail == "stopped":
            tombes.append(service.name)
    return tombes


def _etat_degrade(
    lab: LabDefinition, repo_id: str, meilleur: int | None, maximum: int | None,
) -> LabState | None:
    """L'état dégradé du lab, ou None s'il ne l'est pas."""
    # Un lab qui DÉCLARE des services et dont le moteur ne répond pas est
    # injouable, quelle que soit la note déjà obtenue : le dire avant de lire
    # le score évite d'annoncer « validé » sur un lab qu'on ne peut plus jouer.
    if lab.runtime.services:
        cause = _moteur_indisponible()
        if cause is not None:
            # Deux appels littéraux plutôt qu'une clé calculée : c'est ce qui
            # permet au garde-fou i18n de vérifier que les deux existent.
            detail = (_("lab_state_docker_absent") if cause == MOTEUR_ABSENT
                      else _("lab_state_docker_muet"))
            return LabState(
                lab_id=lab.id, state=DEGRADED,
                label=_("lab_state_degraded"), detail=detail,
                best_score=meilleur, max_score=maximum,
            )

    tombes = _services_degrades(lab, repo_id)
    if tombes:
        return LabState(
            lab_id=lab.id, state=DEGRADED,
            label=_("lab_state_degraded"),
            detail=_("lab_state_degraded_detail", services=", ".join(sorted(tombes))),
            best_score=meilleur, max_score=maximum,
        )
    return None


def _etat_note(root: Path, lab: LabDefinition, meilleur: int, maximum: int | None) -> LabState:
    """L'état d'un lab qui a au moins une note : validé ou tenté.

    UNE NOTE N'EST PAS UNE RÉUSSITE (issue #444). Cette branche lisait « une
    note existe » : un `check` à 0 ou à 67 sur 100 marquait le lab validé. La
    réussite se juge par la règle commune de `get_lab_outcomes` ; un lab noté
    sans réussite est « tenté », avec sa meilleure note.
    """
    reussi = store.get_lab_outcomes(root, {lab.id: lab.exam_passing_score}).get(lab.id, False)
    if reussi:
        return LabState(
            lab_id=lab.id, state=VALIDATED,
            label=_("lab_state_validated"),
            detail=_("lab_state_validated_detail", score=meilleur, max=maximum),
            best_score=meilleur, max_score=maximum,
        )
    return LabState(
        lab_id=lab.id, state=ATTEMPTED,
        label=_("lab_state_attempted"),
        detail=_("lab_state_attempted_detail", score=meilleur, max=maximum),
        best_score=meilleur, max_score=maximum,
    )


def calculer(root: Path, lab: LabDefinition, repo_id: str) -> LabState:
    """L'état d'un lab, et lui seul : aucune commande ne doit le recalculer.

    L'ordre des questions est l'ordre de ce qui prime. Une dégradation d'abord,
    puisqu'elle appelle un geste immédiat quel que soit l'avancement ; la note
    ensuite, parce qu'un lab validé le reste ; puis le travail, puis la simple
    préparation.
    """
    scores = store.get_best_scores(root, [lab.id])
    meilleur, maximum = scores.get(lab.id, (None, None))

    degrade = _etat_degrade(lab, repo_id, meilleur, maximum)
    if degrade is not None:
        return degrade

    if meilleur is not None:
        return _etat_note(root, lab, meilleur, maximum)

    if lab.runtime.type is RuntimeType.SHELL:
        workdir = (lab.path / lab.runtime.workdir).resolve()
        if not workdir.is_dir():
            return LabState(
                lab_id=lab.id, state=NOT_STARTED,
                label=_("lab_state_not_started"),
                detail=_("lab_state_not_started_detail", lab=lab.id),
            )
        depart = _depart_connu(root, lab.id)
        if depart is not None and depart != _empreinte_workdir(workdir):
            return LabState(
                lab_id=lab.id, state=IN_PROGRESS,
                label=_("lab_state_in_progress"),
                detail=_("lab_state_in_progress_detail", path=str(workdir)),
            )
        return LabState(
            lab_id=lab.id, state=READY,
            label=_("lab_state_ready"),
            detail=_("lab_state_ready_detail", path=str(workdir)),
        )

    # Runtime vm : le travail se fait sur la machine, hors de portée d'une
    # empreinte locale. Le point de départ enregistré par `run` dit donc
    # seulement que la préparation a eu lieu.
    if _depart_connu(root, lab.id) is not None:
        return LabState(
            lab_id=lab.id, state=IN_PROGRESS,
            label=_("lab_state_in_progress"),
            detail=_("lab_state_in_progress_vm"),
        )
    return LabState(
        lab_id=lab.id, state=NOT_STARTED,
        label=_("lab_state_not_started"),
        detail=_("lab_state_not_started_detail", lab=lab.id),
    )
