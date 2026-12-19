"""Les contrôles de contenu doivent trouver ce qu'aucun test fonctionnel ne voit.

Un lien mort, un guide disparu, une solution en clair : rien de tout cela
n'empêche un lab de s'exécuter. C'est précisément pourquoi ces défauts
survivaient. Ces tests vérifient donc surtout que le contrôle *échoue* quand il
le doit, et qu'il reste muet là où il n'a rien à dire.

Depuis #139, ils vérifient **la clé et les faits**, jamais la phrase : celle-ci
appartient aux tables de traduction, et l'y chercher ferait échouer la suite au
premier mot reformulé.
"""

from __future__ import annotations

import email.message
import itertools
import urllib.error
import urllib.request
import uuid
from pathlib import Path
from typing import Self

import pytest

from dsoxlab.models.lab import LabDefinition, ValidationConfig
from dsoxlab.models.runtime import RuntimeConfig, RuntimeType
from dsoxlab.validators import content


def _lab(chemin: Path, doc_url: str = "https://example.test/guide") -> LabDefinition:
    return LabDefinition(
        id="lab-test",
        title="Lab de test",
        level="l1",
        path=chemin,
        doc_url=doc_url,
        runtime=RuntimeConfig(type=RuntimeType.SHELL, workdir="work"),
        skills=["test"],
        distros=["almalinux10"],
        validation=ValidationConfig(),
    )


class TestLiensInternes:
    def test_un_lien_mort_est_signale(self, tmp_path: Path) -> None:
        (tmp_path / "README.md").write_text(
            "Voir [le lab](../autre/lab.md) pour la suite.", encoding="utf-8"
        )
        rapport = content.validate_internal_links(_lab(tmp_path))
        assert not rapport.ok
        assert rapport.issues[0].key == "content_broken_links"
        assert "../autre/lab.md" in rapport.issues[0].params["links"]

    def test_un_lien_valide_ne_dit_rien(self, tmp_path: Path) -> None:
        (tmp_path / "cible.md").write_text("cible", encoding="utf-8")
        (tmp_path / "README.md").write_text(
            "Voir [la cible](./cible.md).", encoding="utf-8"
        )
        assert content.validate_internal_links(_lab(tmp_path)).ok

    def test_l_ancre_est_ignoree(self, tmp_path: Path) -> None:
        """`#section` est résolu par le lecteur Markdown, pas par le disque."""
        (tmp_path / "cible.md").write_text("cible", encoding="utf-8")
        (tmp_path / "README.md").write_text(
            "Voir [la section](./cible.md#une-section).", encoding="utf-8"
        )
        assert content.validate_internal_links(_lab(tmp_path)).ok

    def test_une_url_absolue_n_est_pas_de_son_ressort(self, tmp_path: Path) -> None:
        (tmp_path / "README.md").write_text(
            "Voir [le guide](https://example.test/absent).", encoding="utf-8"
        )
        assert content.validate_internal_links(_lab(tmp_path)).ok

    def test_lab_sans_markdown(self, tmp_path: Path) -> None:
        assert content.validate_internal_links(_lab(tmp_path)).ok


class TestSolutionsChiffrees:
    def test_une_solution_en_clair_est_signalee(self, tmp_path: Path) -> None:
        sol = tmp_path / "solution"
        sol.mkdir()
        (sol / "solution.yaml").write_text("- name: en clair\n", encoding="utf-8")
        rapport = content.validate_solutions_encrypted(_lab(tmp_path), sol)
        assert not rapport.ok
        assert rapport.issues[0].key == "content_solution_plaintext"

    def test_une_solution_chiffree_passe(self, tmp_path: Path) -> None:
        sol = tmp_path / "solution"
        sol.mkdir()
        (sol / "solution.yaml").write_text(
            "$ANSIBLE_VAULT;1.1;AES256\n3462383...\n", encoding="utf-8"
        )
        assert content.validate_solutions_encrypted(_lab(tmp_path), sol).ok

    def test_repertoire_absent_n_est_pas_une_faute(self, tmp_path: Path) -> None:
        """Un dépôt sans corrigés a fait un autre choix, pas une erreur."""
        assert content.validate_solutions_encrypted(
            _lab(tmp_path), tmp_path / "nexiste-pas"
        ).ok

    def test_un_readme_dans_solution_n_a_pas_a_etre_chiffre(
        self, tmp_path: Path
    ) -> None:
        sol = tmp_path / "solution"
        sol.mkdir()
        (sol / "README.md").write_text("Comment lire ces corrigés.", encoding="utf-8")
        assert content.validate_solutions_encrypted(_lab(tmp_path), sol).ok

    @pytest.mark.parametrize(
        "nom",
        ["Dockerfile", "Makefile", "main.tf", "ci.yml", "reponses.json", "outil.go"],
    )
    def test_une_solution_sans_extension_connue_est_vue(
        self, tmp_path: Path, nom: str
    ) -> None:
        """Le contrôle tenait une liste blanche de six extensions.

        Un `Dockerfile` de solution n'était donc même pas ouvert, et le
        contrôle concluait au vert sans l'avoir regardé. Mesuré sur les 22
        catalogues : un cas réel passait ainsi, dans un dépôt qui ne déclare
        pas ses solutions en clair. Une liste blanche de langages est toujours
        en retard sur ce que les labs emploient.
        """
        sol = tmp_path / "solution"
        sol.mkdir()
        (sol / nom).write_text("FROM alpine\nRUN la reponse\n", encoding="utf-8")

        rapport = content.validate_solutions_encrypted(_lab(tmp_path), sol)

        assert not rapport.ok
        assert rapport.issues[0].key == "content_solution_plaintext"

    def test_un_binaire_dans_solution_n_est_pas_inquiete(
        self, tmp_path: Path
    ) -> None:
        """Une archive ou une image ne révèle pas la réponse à la lecture.

        Le chiffrer n'apprendrait rien à personne, et un contrôle qui crie
        pour rien se fait désactiver.
        """
        sol = tmp_path / "solution"
        sol.mkdir()
        (sol / "depot.bundle").write_bytes(b"PK\x03\x04\x00\x00salut\x00")

        assert content.validate_solutions_encrypted(_lab(tmp_path), sol).ok

    def test_un_binaire_chiffre_reste_accepte(self, tmp_path: Path) -> None:
        """Le cas de bord : chiffré, un ex-binaire devient du texte vault."""
        sol = tmp_path / "solution"
        sol.mkdir()
        (sol / "archive.tar").write_text(
            "$ANSIBLE_VAULT;1.1;AES256\n3462383\n", encoding="utf-8"
        )

        assert content.validate_solutions_encrypted(_lab(tmp_path), sol).ok


class TestDocUrl:
    def test_url_qui_repond(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(content.urllib.request, "urlopen", _reponse(200))
        assert content.check_doc_url(_lab(tmp_path)) is None

    def test_page_disparue(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        def _404(*_a: object, **_k: object) -> None:
            raise urllib.error.HTTPError("u", 404, "Not Found", {}, None)  # type: ignore[arg-type]

        monkeypatch.setattr(content.urllib.request, "urlopen", _404)
        souci = content.check_doc_url(_lab(tmp_path))
        assert souci is not None
        assert souci.key == "content_doc_url_status"
        assert souci.params["code"] == 404

    def test_head_refuse_mais_get_repond(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Des sites refusent HEAD et servent GET : ce n'est pas une page morte."""
        appels: list[int] = []

        def _selon_appel(*_a: object, **_k: object) -> object:
            appels.append(1)
            if len(appels) == 1:
                raise urllib.error.HTTPError("u", 405, "Not Allowed", {}, None)  # type: ignore[arg-type]
            return _Reponse(200)

        monkeypatch.setattr(content.urllib.request, "urlopen", _selon_appel)
        souci = content.check_doc_url(_lab(tmp_path))
        # La page répond, mais le repli en GET se signale : le site bloque ce
        # user-agent dans toute méthode autre que HEAD.
        assert souci is not None and souci.key == "content_doc_url_head_refused"
        assert len(appels) == 2

    def test_hors_ligne(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        def _boum(*_a: object, **_k: object) -> None:
            raise urllib.error.URLError("network is unreachable")

        monkeypatch.setattr(content.urllib.request, "urlopen", _boum)
        souci = content.check_doc_url(_lab(tmp_path), attente=0)
        assert souci is not None and souci.key == "content_doc_url_unreachable"

    def test_une_coupure_passagere_donne_lieu_a_un_reessai(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Le cas mesuré sur la CI Kubernetes : la deuxième tentative répond.

        Quatre guides y ont été déclarés injoignables sur un `Connection reset
        by peer`, les quatre rendaient 200 depuis un poste, et un simple
        `rerun` du même commit est passé au vert. Sans réessai, ce faux rouge
        apprend surtout à relancer la CI sans lire le message.
        """
        appels: list[int] = []

        def _selon_appel(*_a: object, **_k: object) -> object:
            appels.append(1)
            if len(appels) == 1:
                raise urllib.error.URLError("connection reset by peer")
            return _Reponse(200)

        monkeypatch.setattr(content.urllib.request, "urlopen", _selon_appel)
        assert content.check_doc_url(_lab(tmp_path), attente=0) is None
        assert len(appels) == 2

    def test_un_statut_n_est_jamais_reessaye(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Un 404 ne devient pas un 200 parce qu'on insiste."""
        appels: list[int] = []

        def _quatre_cent_quatre(*_a: object, **_k: object) -> None:
            appels.append(1)
            raise urllib.error.HTTPError("u", 404, "Not Found", {}, None)  # type: ignore[arg-type]

        monkeypatch.setattr(content.urllib.request, "urlopen", _quatre_cent_quatre)
        souci = content.check_doc_url(_lab(tmp_path), attente=0)
        assert souci is not None and souci.key == "content_doc_url_status"
        assert len(appels) == 1, "un statut est une réponse, pas un incident"


class TestDocUrlsDedupliquees:
    """Plusieurs labs jumellent la même leçon : une seule requête suffit."""

    def test_une_seule_requete_pour_une_url_partagee(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Mesuré sur kubernetes-dsoxlab-training : 58 requêtes pour 35 URL.

        Une page y était demandée quatre fois dans la même seconde, ce qui est
        le suspect le plus probable de la coupure qu'on a subie le jour où le
        catalogue est passé de 53 à 58 labs.
        """
        appels: list[str] = []

        def _compter(requete: object, **_k: object) -> _Reponse:
            appels.append(getattr(requete, "full_url", ""))
            return _Reponse(200)

        monkeypatch.setattr(content.urllib.request, "urlopen", _compter)
        labs = [_lab(tmp_path / f"l{i}") for i in range(4)]
        assert content.check_doc_urls(labs, attente=0) == []
        assert len(appels) == 1, "quatre labs, une leçon, une requête"

    def test_le_verdict_est_rattache_a_chaque_lab(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Dédupliquer les requêtes, pas les résultats : chaque lab est nommé."""

        def _quatre_cent_quatre(*_a: object, **_k: object) -> None:
            raise urllib.error.HTTPError("u", 404, "Not Found", {}, None)  # type: ignore[arg-type]

        monkeypatch.setattr(content.urllib.request, "urlopen", _quatre_cent_quatre)
        labs = [_lab(tmp_path / f"l{i}") for i in range(3)]
        resultats = content.check_doc_urls(labs, attente=0)

        assert len(resultats) == 3
        # Et le chemin désigne le lab concerné, pas celui qui a payé la requête.
        for (_lab_id, _url, souci), lab in zip(resultats, labs, strict=True):
            assert souci.path == lab.path / "lab.yaml"

    def test_schema_inattendu(self, tmp_path: Path) -> None:
        souci = content.check_doc_url(_lab(tmp_path, doc_url="ftp://exemple/guide"))
        assert souci is not None
        assert souci.key == "content_doc_url_scheme"
        assert souci.params["scheme"] == "ftp"

    def test_sans_schema_du_tout(self, tmp_path: Path) -> None:
        """Une clé à part : « (aucun) » serait le seul mot non traduit."""
        souci = content.check_doc_url(_lab(tmp_path, doc_url="exemple.test/guide"))
        assert souci is not None and souci.key == "content_doc_url_no_scheme"

    def test_sans_doc_url(self, tmp_path: Path) -> None:
        assert content.check_doc_url(_lab(tmp_path, doc_url="")) is None


class _Horloge:
    """Une horloge factice : `sleep` avance le temps au lieu de l'attendre."""

    def __init__(self) -> None:
        self.maintenant = 0.0
        self.sommeils: list[float] = []

    def monotonic(self) -> float:
        return self.maintenant

    def sleep(self, duree: float) -> None:
        self.sommeils.append(duree)
        self.maintenant += max(0.0, duree)


@pytest.fixture
def horloge(monkeypatch: pytest.MonkeyPatch) -> _Horloge:
    h = _Horloge()
    monkeypatch.setattr(content.time, "monotonic", h.monotonic)
    monkeypatch.setattr(content.time, "sleep", h.sleep)
    return h


def _erreur(code: int, entetes: dict[str, str] | None = None) -> urllib.error.HTTPError:
    return urllib.error.HTTPError(
        "u", code, "x", email.message.Message() if entetes is None else _message(entetes), None
    )


def _message(entetes: dict[str, str]) -> email.message.Message:
    m = email.message.Message()
    for nom, valeur in entetes.items():
        m[nom] = valeur
    return m


class TestContratDuSite:
    """Les règles de consultation que le site applique aux outils dsoxlab.

    Le pare-feu du site laisse passer sans condition un user-agent qui contient
    `doc-url-check` **en HEAD**, bloque ce même user-agent dans toute autre
    méthode, et signale une rafale. Ces tests tiennent chaque règle.
    """

    def _capturer(
        self, monkeypatch: pytest.MonkeyPatch, statuts: list[object]
    ) -> list[urllib.request.Request]:
        requetes: list[urllib.request.Request] = []

        def _ouvrir(requete: urllib.request.Request, **_k: object) -> _Reponse:
            requetes.append(requete)
            suivant = statuts.pop(0) if len(statuts) > 1 else statuts[0]
            if isinstance(suivant, Exception):
                raise suivant
            assert isinstance(suivant, _Reponse)
            return suivant

        monkeypatch.setattr(content.urllib.request, "urlopen", _ouvrir)
        return requetes

    def test_user_agent_identifie_l_outil_sa_version_et_sa_page(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from dsoxlab import __version__

        requetes = self._capturer(monkeypatch, [_Reponse(200)])
        assert content.check_doc_url(_lab(tmp_path)) is None
        ua = requetes[0].get_header("User-agent")
        assert ua == (
            f"dsoxlab-doc-url-check/{__version__} "
            "(+https://www.stephane-robert.info/docs/dsoxlab/)"
        )
        assert "Mozilla" not in ua
        assert requetes[0].get_method() == "HEAD"

    def test_un_identifiant_d_execution_par_lot(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, horloge: _Horloge
    ) -> None:
        requetes = self._capturer(monkeypatch, [_Reponse(200)])
        labs = [_lab(tmp_path / f"l{i}", doc_url=f"https://example.test/g{i}") for i in range(3)]
        assert content.check_doc_urls(labs, attente=0) == []
        ids = {r.get_header("X-dsoxlab-run") for r in requetes}
        assert len(ids) == 1
        (run,) = ids
        assert run is not None and uuid.UUID(run).version == 4

    def test_un_403_est_un_blocage_sans_get_ni_reessai(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        requetes = self._capturer(monkeypatch, [_erreur(403)])
        souci = content.check_doc_url(_lab(tmp_path), attente=0)
        assert souci is not None and souci.key == "content_doc_url_blocked"
        assert [r.get_method() for r in requetes] == ["HEAD"]

    def test_un_202_challenge_est_un_blocage(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        defi = _Reponse(202, {"x-amzn-waf-action": "challenge"})
        requetes = self._capturer(monkeypatch, [defi])
        souci = content.check_doc_url(_lab(tmp_path), attente=0)
        assert souci is not None and souci.key == "content_doc_url_blocked"
        assert len(requetes) == 1

    def test_un_405_passe_en_get_et_se_signale(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        requetes = self._capturer(monkeypatch, [_erreur(405), _Reponse(200)])
        souci = content.check_doc_url(_lab(tmp_path), attente=0)
        assert souci is not None and souci.key == "content_doc_url_head_refused"
        assert [r.get_method() for r in requetes] == ["HEAD", "GET"]

    def test_un_429_respecte_retry_after_puis_s_arrete_a_trois(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, horloge: _Horloge
    ) -> None:
        requetes = self._capturer(monkeypatch, [_erreur(429, {"Retry-After": "7"})])
        souci = content.check_doc_url(_lab(tmp_path), attente=0.5)
        assert souci is not None and souci.key == "content_doc_url_rate_limited"
        assert len(requetes) == 3, "trois tentatives au plus"
        assert 7 in horloge.sommeils, "Retry-After respecté"

    def test_un_429_sans_retry_after_attend_de_plus_en_plus(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, horloge: _Horloge
    ) -> None:
        self._capturer(monkeypatch, [_erreur(429), _erreur(429), _Reponse(200)])
        assert content.check_doc_url(_lab(tmp_path), attente=1.0) is None
        assert horloge.sommeils == [1.0, 2.0]

    def test_plafond_de_150_url_par_execution(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, horloge: _Horloge
    ) -> None:
        requetes = self._capturer(monkeypatch, [_Reponse(200)])
        labs = [
            _lab(tmp_path / f"l{i}", doc_url=f"https://example.test/g{i}") for i in range(152)
        ]
        resultats = content.check_doc_urls(labs, attente=0)
        assert len(requetes) == 150
        assert [s.key for _l, _u, s in resultats] == ["content_doc_url_not_checked"] * 2

    def test_cinq_requetes_par_seconde_au_plus(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, horloge: _Horloge
    ) -> None:
        instants: list[float] = []

        def _ouvrir(*_a: object, **_k: object) -> _Reponse:
            instants.append(horloge.maintenant)
            return _Reponse(200)

        monkeypatch.setattr(content.urllib.request, "urlopen", _ouvrir)
        labs = [_lab(tmp_path / f"l{i}", doc_url=f"https://example.test/g{i}") for i in range(11)]
        content.check_doc_urls(labs, attente=0)
        ecarts = [b - a for a, b in itertools.pairwise(instants)]
        assert min(ecarts) >= 0.2 - 1e-9

    def test_aucune_requete_hors_du_catalogue(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, horloge: _Horloge
    ) -> None:
        requetes = self._capturer(monkeypatch, [_Reponse(200)])
        labs = [_lab(tmp_path / f"l{i}", doc_url=f"https://example.test/g{i}") for i in range(5)]
        content.check_doc_urls(labs, attente=0)
        assert {r.full_url for r in requetes} <= {lab.doc_url for lab in labs}


class _Reponse:
    def __init__(self, status: int, entetes: dict[str, str] | None = None) -> None:
        self.status = status
        self.headers = _message(entetes or {})

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_exc: object) -> None:
        return None


def _reponse(status: int):  # fabrique de doublure
    def _ouvrir(*_a: object, **_k: object) -> _Reponse:
        return _Reponse(status)

    return _ouvrir


class TestBareme:
    """Le score se calcule par test : un test de plus décale tout le barème."""

    def _lab_note(self, tmp_path: Path, taches: int, tests: int) -> LabDefinition:
        ch = tmp_path / "challenge"
        (ch / "tests").mkdir(parents=True)
        points = 100 // taches
        corps = f"**Format** : {taches} tâches, {points * taches} points.\n\n"
        corps += "".join(
            f"### Tâche {i} — quelque chose ({points} pts)\n\n" for i in range(1, taches + 1)
        )
        (ch / "README.fr.md").write_text(corps, encoding="utf-8")
        (ch / "tests" / "test_functional.py").write_text(
            "".join(f"def test_{i}(host):\n    assert True\n\n" for i in range(tests)),
            encoding="utf-8",
        )
        return _lab(tmp_path)

    def test_un_test_de_plus_est_signale(self, tmp_path: Path) -> None:
        rapport = content.validate_scoring(self._lab_note(tmp_path, taches=5, tests=6))
        assert not rapport.ok
        assert rapport.issues[0].key == "content_scoring_tasks_vs_tests"
        assert rapport.issues[0].params == {"tasks": 5, "tests": 6}

    def test_un_pour_un_passe(self, tmp_path: Path) -> None:
        assert content.validate_scoring(self._lab_note(tmp_path, taches=5, tests=5)).ok

    def test_sans_bareme_par_tache_le_controle_se_tait(self, tmp_path: Path) -> None:
        """Un examen blanc peut vérifier plusieurs points par tâche."""
        ch = tmp_path / "challenge"
        (ch / "tests").mkdir(parents=True)
        (ch / "README.fr.md").write_text(
            "### Tâche 1 — sans points annoncés\n", encoding="utf-8"
        )
        (ch / "tests" / "test_functional.py").write_text(
            "def test_a(h): ...\ndef test_b(h): ...\n", encoding="utf-8"
        )
        assert content.validate_scoring(_lab(tmp_path)).ok

    def test_les_sections_ne_sont_pas_comptees_comme_taches(self, tmp_path: Path) -> None:
        """`## Section A (20 pts)` totalise ses `###` : la compter doublerait."""
        ch = tmp_path / "challenge"
        (ch / "tests").mkdir(parents=True)
        (ch / "README.fr.md").write_text(
            "**Format** : 2 tâches, 20 points.\n\n"
            "## Section A — bloc (20 pts)\n\n"
            "### Tâche 1 — a (10 pts)\n\n### Tâche 2 — b (10 pts)\n",
            encoding="utf-8",
        )
        (ch / "tests" / "test_functional.py").write_text(
            "def test_a(h): ...\ndef test_b(h): ...\n", encoding="utf-8"
        )
        assert content.validate_scoring(_lab(tmp_path)).ok


class TestPariteLangues:
    def test_traduction_manquante(self, tmp_path: Path) -> None:
        (tmp_path / "README.fr.md").write_text("cours", encoding="utf-8")
        rapport = content.validate_language_parity(_lab(tmp_path))
        assert not rapport.ok
        assert rapport.issues[0].key == "content_missing_english"
        assert rapport.issues[0].params["name"] == "README.md"

    def test_les_deux_langues_presentes(self, tmp_path: Path) -> None:
        (tmp_path / "README.fr.md").write_text("cours", encoding="utf-8")
        (tmp_path / "README.md").write_text("course", encoding="utf-8")
        assert content.validate_language_parity(_lab(tmp_path)).ok


class TestCibles:
    def _lab_vm(self, tmp_path: Path, host: str) -> LabDefinition:
        from dsoxlab.models.runtime import Target

        lab = _lab(tmp_path)
        lab.runtime.type = RuntimeType.VM
        lab.runtime.targets = [Target(name="rhel", host=host)]
        return lab

    def test_hote_inconnu(self, tmp_path: Path) -> None:
        rapport = content.validate_targets(
            self._lab_vm(tmp_path, "absent.lab"), {"present.lab"}
        )
        assert not rapport.ok
        assert rapport.issues[0].key == "content_target_host_unknown"
        assert rapport.issues[0].params["host"] == "absent.lab"

    def test_hote_connu(self, tmp_path: Path) -> None:
        assert content.validate_targets(
            self._lab_vm(tmp_path, "present.lab"), {"present.lab"}
        ).ok

    def test_sans_infra_declaree_le_controle_se_tait(self, tmp_path: Path) -> None:
        """Un dépôt 100 % shell n'a pas d'`infra.hosts` : ce n'est pas une faute."""
        assert content.validate_targets(self._lab_vm(tmp_path, "x.lab"), set()).ok


class TestPerimetreDuContenu:
    """Ce que le contrôle doit refuser de regarder (issue #238).

    Le défaut ne se voyait pas comme un faux positif mais comme un verdict
    instable : `validate-structure` accusait trois labs de `terraform-training`
    après un `run`, et les déclarait bons après un `clean`. La cause était le
    README du provider `dmacvicar/libvirt`, déposé par Terraform dans
    `challenge/work/.terraform/`, dont les liens relatifs pointent vers
    l'arborescence GitHub du provider, absente de l'archive distribuée.

    Un contrôle dont la sortie dépend de l'ordre des commandes n'est plus un
    contrôle : on apprend à ignorer sa sortie, et c'est alors le vrai défaut de
    structure qui passe inaperçu.
    """

    def _poser(self, racine: Path, relatif: str) -> None:
        fichier = racine / relatif
        fichier.parent.mkdir(parents=True, exist_ok=True)
        fichier.write_text("Voir [la doc](./docs/absent.md).", encoding="utf-8")

    def test_le_repertoire_de_travail_est_hors_perimetre(self, tmp_path: Path) -> None:
        """Le cas réel : un README de provider tiré par Terraform."""
        self._poser(
            tmp_path,
            "work/.terraform/providers/registry.terraform.io/dmacvicar/libvirt/"
            "0.9.9/linux_amd64/README.md",
        )

        assert content.validate_internal_links(_lab(tmp_path)).ok

    def test_un_fichier_du_workdir_est_hors_perimetre_meme_sans_cache(
        self, tmp_path: Path
    ) -> None:
        """`run` le peuple, `clean` le retire : personne ne l'a écrit à la main."""
        self._poser(tmp_path, "work/NOTES.md")

        assert content.validate_internal_links(_lab(tmp_path)).ok

    @pytest.mark.parametrize("cache", [".terraform", ".venv", "node_modules", "vendor"])
    def test_les_caches_d_outillage_sont_hors_perimetre_ou_qu_ils_soient(
        self, tmp_path: Path, cache: str
    ) -> None:
        """Le défaut n'est pas propre à Terraform, ni au workdir.

        Tout cache déposé par l'outillage d'un lab porte de la documentation
        tierce que l'auteur ne peut pas corriger.
        """
        self._poser(tmp_path, f"{cache}/quelque/part/README.md")

        assert content.validate_internal_links(_lab(tmp_path)).ok

    def test_le_contenu_de_l_auteur_reste_controle(self, tmp_path: Path) -> None:
        """La régression à craindre : tout exclure et ne plus rien contrôler."""
        self._poser(tmp_path, "README.md")
        self._poser(tmp_path, "course/01-intro.md")

        rapport = content.validate_internal_links(_lab(tmp_path))

        assert not rapport.ok
        assert len(rapport.issues) == 2

    def test_la_parite_de_langue_a_le_meme_perimetre(self, tmp_path: Path) -> None:
        """Un README de provider n'a pas à être traduit par l'auteur du lab."""
        (tmp_path / "work" / ".terraform").mkdir(parents=True)
        (tmp_path / "work" / ".terraform" / "GUIDE.fr.md").write_text("x", encoding="utf-8")

        assert content.validate_language_parity(_lab(tmp_path)).ok

    def test_la_parite_reste_exigee_du_contenu_de_l_auteur(self, tmp_path: Path) -> None:
        (tmp_path / "scenario.fr.md").write_text("x", encoding="utf-8")

        rapport = content.validate_language_parity(_lab(tmp_path))

        assert not rapport.ok
        assert rapport.issues[0].key == "content_missing_english"
