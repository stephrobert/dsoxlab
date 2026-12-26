"""Réglages communs à toute la suite unitaire.

Un test unitaire ne doit mesurer que le code, jamais la machine qui l'exécute ni
le réseau du moment. `test_doctor.py` porte déjà cette règle pour terraform,
ansible et les prérequis matériels — « sans cela, ces tests mesurent la machine
qui les exécute : ils passaient en local et échouaient sur un runner CI ».

Le contrôle d'accès sortant ajouté en 0.1.81 a rouvert la brèche, et plus
largement : il ouvrait de **vraies connexions**. Six fichiers de tests
appelaient `collect_checks` sans le savoir, chacun payant jusqu'à trois délais
d'attente et rendant un verdict différent selon que le réseau répondait ou non.
Les mêmes tests passaient sur un runner GitHub et échouaient derrière un
pare-feu — c'est-à-dire qu'ils ne mesuraient plus ce qu'ils prétendaient.
"""

from __future__ import annotations

import logging
from collections.abc import Iterator
from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def _journal_sans_survivant() -> Iterator[None]:
    """Aucun handler de journal ne survit au test qui l'a posé.

    `configurer()` attache un `RotatingFileHandler` sur
    `XDG_STATE_HOME/dsoxlab/dsoxlab.log`, donc, en test, sur un `tmp_path`.
    Rien ne le retirait à la fin : pytest supprimait le répertoire, le handler
    restait accroché à un fichier disparu, et la première écriture suivante
    faite **hors** d'une invocation CLI — la complétion, par exemple, que Click
    traite avant le callback racine — sortait en « --- Logging error --- » au
    milieu de la sortie d'un autre test.

    Et il y a pire que le fichier : le handler de console pointe sur le `stderr`
    que `CliRunner` remplace pendant l'invocation, puis **referme**. Toute
    journalisation ultérieure sort alors en « ValueError: I/O operation on
    closed file », par-dessus la sortie d'un autre test.

    Le symptôme était donc à la fois lointain et dépendant de l'ordre
    alphabétique des fichiers : le premier test qui invoque la CLI lègue ses
    handlers aux suivants. Vécu en ajoutant `test_audit_030.py`, qui a pris
    cette place et fait échouer `test_completion.py`.

    On retire donc les deux, sur le logger que `configurer()` équipe vraiment —
    `dsoxlab`, et non la racine du logging.
    """
    from dsoxlab import logging_setup

    yield
    logging_setup._retirer_les_notres(logging.getLogger("dsoxlab"))


@pytest.fixture(autouse=True)
def _aucun_acces_reseau(monkeypatch: pytest.MonkeyPatch) -> None:
    """Neutralise l'unique sonde réseau de `doctor`, pour toute la suite.

    On neutralise `_joignable`, pas `socket.create_connection` : ce dernier sert
    aussi à `runtimes/services.py` pour attendre qu'un conteneur écoute, et le
    rendre toujours vrai ferait passer des tests de services qui ne prouveraient
    plus rien.

    Un test qui veut éprouver le contrôle lui-même repatche `_joignable` par
    dessus — c'est ce que fait `test_cloud_init_degrade.py`, et le monkeypatch
    le plus récent l'emporte.
    """
    from dsoxlab.services import doctor

    monkeypatch.setattr(doctor, "_joignable", lambda hote: True)


#: Les variables par lesquelles git désigne SON dépôt à un sous-processus.
_VARIABLES_GIT = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR",
                  "GIT_OBJECT_DIRECTORY", "GIT_PREFIX")


@pytest.fixture(autouse=True)
def _sans_les_preferences_de_l_appelant(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Les préférences du poste (``~/.config/dsoxlab/config.toml``) restent dehors.

    Un réglage posé par l'utilisateur dans l'espace (langue de l'interface,
    verbosité d'Ansible, vérification des mises à jour) était lu par la suite :
    six tests échouaient en local et passaient en CI, où le fichier n'existe pas
    (mesuré le 2026-12-13, avec ``interface.lang = "fr"``).

    On ne redéfinit pas ``XDG_CONFIG_HOME`` : mise le lit aussi, et le shim
    ``terraform`` perdait sa version. Seul le chemin du fichier de dsoxlab est
    détourné, et seulement tant que le test garde le ``HOME`` et le
    ``XDG_CONFIG_HOME`` du poste : un test qui pose les siens lit ses préférences.
    """
    import os

    from dsoxlab import preferences

    original = preferences.chemin
    home, xdg = os.environ.get("HOME"), os.environ.get("XDG_CONFIG_HOME")
    isole = tmp_path / "config-isolee" / "dsoxlab" / "config.toml"

    def _chemin() -> Path:
        if os.environ.get("HOME") != home or os.environ.get("XDG_CONFIG_HOME") != xdg:
            return original()
        return isole

    monkeypatch.setattr(preferences, "chemin", _chemin)


@pytest.fixture(autouse=True)
def _git_sans_le_depot_de_l_appelant(monkeypatch: pytest.MonkeyPatch) -> None:
    """Un test qui crée son dépôt git jetable ne doit parler qu'à lui.

    Un hook git (pre-push, pre-commit) exporte ``GIT_DIR`` et ses voisines vers
    ses sous-processus, et le fait toujours depuis un worktree. Héritées par la
    suite, elles faisaient viser à chaque ``git`` lancé par un test le dépôt de
    dsoxlab lui-même au lieu du dépôt d'essai : 37 tests en échec au pre-push
    depuis un worktree, tous verts lancés à la main (mesuré le 2026-11-14).
    """
    for nom in _VARIABLES_GIT:
        monkeypatch.delenv(nom, raising=False)


# ── un catalogue d'essai, partagé par toute la suite ────────────────────────
#
# Il vivait dans `test_json_output.py`, où il a été écrit ; trois fichiers en
# ont besoin depuis. Le dupliquer aurait produit trois catalogues qui dérivent,
# et le premier défaut de contrat aurait été trouvé dans un seul des trois.

_META = """\
repo:
  id: catalogue-essai
  category: domaine
sections:
  - id: domaine
    title: Domaine
    labs:
      - domaine/premier
      - domaine/second
"""

_LAB = """\
id: {ident}
title: {titre}
level: l1
skills: [une-competence]
distros: [alma10]
doc_url: https://exemple.test/guide
runtime:
  type: shell
  workdir: challenge/work
"""


def _poser_lab(racine: Path, ident: str, titre: str) -> Path:
    """Un lab conforme au contrat, réduit à ce que les validators exigent."""
    lab = racine / "labs" / "domaine" / ident
    (lab / "challenge" / "tests").mkdir(parents=True)
    (lab / "lab.yaml").write_text(
        _LAB.format(ident=ident, titre=titre), encoding="utf-8"
    )
    (lab / "README.md").write_text(f"# {titre}\n", encoding="utf-8")
    (lab / "challenge" / "README.md").write_text("# Challenge\n", encoding="utf-8")
    (lab / "challenge" / "tests" / "test_functional.py").write_text(
        "def test_la_chose_est_faite() -> None:\n    assert True\n", encoding="utf-8"
    )
    return lab


@pytest.fixture
def catalogue(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Un catalogue minimal, conforme, et sans le moindre chemin personnel.

    ``LAB_HOME`` le désigne : c'est aussi ce que lit ``--lab-home``, donc les
    commandes le trouvent sans qu'aucun test ne dépende du répertoire courant.
    Les répertoires XDG partent dans le ``tmp_path``, faute de quoi cette suite
    écrirait un journal dans le répertoire personnel de qui la lance.
    """
    racine = tmp_path / "catalogue"
    racine.mkdir()
    (racine / "meta.yml").write_text(_META, encoding="utf-8")
    _poser_lab(racine, "premier", "Le premier")
    _poser_lab(racine, "second", "Le second")

    monkeypatch.setenv("LAB_HOME", str(racine))
    monkeypatch.setenv("DSOXLAB_LANG", "en")
    for variable in ("XDG_STATE_HOME", "XDG_CACHE_HOME", "XDG_DATA_HOME"):
        monkeypatch.setenv(variable, str(tmp_path / variable.lower()))
    return racine


@pytest.fixture(autouse=True)
def _etc_hosts_jetable(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Aucun test n'écrit dans le vrai ``/etc/hosts`` (issue #535).

    ``provision`` et ``destroy`` tiennent un bloc dans ce fichier, et passent par
    ``sudo -n`` quand il est protégé. Or un runner CI a un ``sudo`` sans mot de
    passe : un test qui provisionne pour de faux réécrirait le fichier du runner.
    Le fichier est donc redirigé vers un fichier jetable, pour toute la suite.
    """
    from dsoxlab.infra import noms_hotes

    faux = tmp_path / "etc-hosts"
    faux.write_text("127.0.0.1 localhost\n", encoding="utf-8")
    monkeypatch.setattr(noms_hotes, "FICHIER_HOSTS", faux)
