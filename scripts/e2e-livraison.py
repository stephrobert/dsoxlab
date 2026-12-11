#!/usr/bin/env python3
"""Test de livraison : jouer toutes les commandes de dsoxlab avant un tag.

La CI joue la suite unitaire et le lab de démonstration, mais pas le chemin des
machines : elle n'a ni KVM garanti, ni Incus, ni le temps de provisionner. Or
c'est là que se trouvaient les défauts des 0.11.x, tous trouvés après la
publication : `ansible-playbook` absent du PATH d'un `uv tool install`, puis
`ansible-galaxy`, le FQDN doublé de l'issue #413, et un `provision` rejoué qui
sortait en 4 après tout changement de cloud-init.

Ce script se joue donc sur une machine qui a KVM, Incus et Docker, avant chaque
livraison. Il :

1. construit la roue du dépôt et l'installe comme un apprenant, par
   `uv tool install`, dans un HOME neuf, sans aucun Ansible dans le PATH ;
2. joue la suite `tests_e2e/` (le lab de démonstration, de bout en bout) ;
3. crée un catalogue avec `dsoxlab new`, y pose le catalogue de test de
   `tests_livraison/catalogue/`, le publie dans un dépôt git local et
   l'installe par `catalog add`, comme un apprenant l'installerait ;
4. joue sur ce catalogue **toutes** les commandes de l'outil, sur chaque
   provider disponible : diagnostic et réparation, provisionnement, labs `vm`
   et `shell` du `run` au `clean`, hôte optionnel, snapshot, service Docker,
   arrêt et reprise des machines, VM jetable, destruction ;
5. refuse le verdict si une commande de l'outil n'a été lancée par aucune
   étape : une commande ajoutée plus tard sans étape fait échouer le test ;
6. écrit un verdict lié au commit, que `scripts/check-release.py` exige avant
   de laisser poser un tag.

Chaque étape vérifie son code de sortie, l'absence de trace Python, et souvent
l'effet réel sur la machine (un fichier, un conteneur, un domaine libvirt).
La sortie complète de chaque étape est gardée dans un journal.

Usage :
    python3 scripts/e2e-livraison.py                     # tous les providers présents
    python3 scripts/e2e-livraison.py --providers kvm     # un seul provider
    python3 scripts/e2e-livraison.py --garder            # garder le HOME de test

Sortie 0 : tout est joué et vert, le verdict autorise le tag.
Sortie 1 : au moins une étape a échoué, ou une commande n'a pas été jouée.
Sortie 2 : la machine ne permet pas le test (ni KVM ni Incus, Docker absent…).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
FIXTURE = RACINE / "tests_livraison" / "catalogue"
ETAT = (
    Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state")
    / "dsoxlab"
    / "livraison"
)

CATALOGUE = "e2e-livraison"
CIBLE = "e2e-cible.lab"
OPTION = "e2e-option.lab"
#: Un hôte commun qu'aucun lab ne cite : seul un `provision` complet le monte.
TEMOIN = "e2e-temoin.lab"
JETABLE = "e2e-jetable"
JETON = "e2e-livraison"
#: Les labs du catalogue de test, dans l'ordre du parcours.
LABS = ("vm-machine", "vm-option", "shell-service", "shell-variante")
#: Le réseau du catalogue de test. Il doit être libre sur la machine.
CIDR = "10.10.251.0/24"
RESEAU = "lab-e2eliv"

DELAI = 300
DELAI_INFRA = 1800
TRACE = "Traceback (most recent call last)"


# ── Journal et verdict ────────────────────────────────────────────────────────


@dataclass
class Resultat:
    nom: str
    commande: str
    code: int | None
    attendu: list[int]
    ok: bool
    duree: float
    journal: str
    raison: str = ""
    couvre: str = ""


@dataclass
class Campagne:
    dossier: Path
    resultats: list[Resultat] = field(default_factory=list)
    couvertes: set[str] = field(default_factory=set)
    numero: int = 0

    def journal(self, nom: str) -> Path:
        self.numero += 1
        propre = re.sub(r"[^a-z0-9]+", "-", nom.lower()).strip("-")[:60]
        return self.dossier / "journal" / f"{self.numero:03d}-{propre}.txt"

    def noter(self, r: Resultat) -> None:
        self.resultats.append(r)
        marque = "\033[32mok\033[0m" if r.ok else "\033[31mKO\033[0m"
        code = "-" if r.code is None else str(r.code)
        print(f"  [{marque}] {r.nom}  (code {code}, {r.duree:.0f} s)", flush=True)
        if not r.ok:
            print(f"         {r.raison}\n         journal : {r.journal}", flush=True)

    @property
    def echecs(self) -> list[Resultat]:
        return [r for r in self.resultats if not r.ok]


# ── Le poste de l'apprenant ───────────────────────────────────────────────────


class Poste:
    """Un HOME neuf où dsoxlab est installé depuis la roue, comme par un apprenant."""

    def __init__(self, campagne: Campagne) -> None:
        self.campagne = campagne
        self.home = campagne.dossier / "home"
        self.home.mkdir(parents=True)
        self.bin = self.home / ".local" / "bin"
        self.dsoxlab = self.bin / "dsoxlab"
        self.langue = "fr"
        self.env = self._environnement()

    def _environnement(self) -> dict[str, str]:
        chemins = [str(self.bin)]
        # Terraform est un prérequis du poste, pas de dsoxlab : on garde son
        # répertoire, et lui seul, quand il vit hors des répertoires système.
        terraform = shutil.which("terraform")
        if terraform:
            dossier = str(Path(terraform).resolve().parent)
            if dossier not in ("/usr/bin", "/bin", "/usr/local/bin"):
                chemins.append(dossier)
        chemins += ["/usr/local/bin", "/usr/bin", "/bin", "/usr/sbin", "/sbin"]
        env = {
            "HOME": str(self.home),
            "PATH": os.pathsep.join(chemins),
            "LANG": "C.UTF-8",
            "TERM": "dumb",
            "COLUMNS": "120",
            "DSOXLAB_NO_UPDATE_CHECK": "1",
            "GIT_AUTHOR_NAME": "e2e",
            "GIT_AUTHOR_EMAIL": "e2e@example.invalid",
            "GIT_COMMITTER_NAME": "e2e",
            "GIT_COMMITTER_EMAIL": "e2e@example.invalid",
        }
        # Le cache d'uv n'est que du téléchargement : le partager accélère sans
        # rien changer à ce qui est installé. Un sandbox l'interdit parfois, d'où
        # UV_NO_CACHE transmis tel quel.
        for nom in ("UV_NO_CACHE", "UV_CACHE_DIR", "DOCKER_HOST", "XDG_RUNTIME_DIR"):
            if os.environ.get(nom):
                env[nom] = os.environ[nom]
        if "UV_CACHE_DIR" not in env and "UV_NO_CACHE" not in env:
            env["UV_CACHE_DIR"] = str(Path.home() / ".cache" / "uv")
        return env

    def ansible_dans_le_path(self) -> list[str]:
        return [
            nom
            for nom in ("ansible-playbook", "ansible-galaxy")
            if shutil.which(nom, path=self.env["PATH"])
        ]

    @property
    def clone(self) -> Path:
        return self.home / ".local" / "share" / "dsoxlab" / "catalogs" / CATALOGUE

    @property
    def ssh_config(self) -> Path:
        return self.home / ".cache" / "dsoxlab" / CATALOGUE / "ssh_config"

    def executer(
        self,
        nom: str,
        argv: list[str],
        *,
        couvre: str = "",
        codes: tuple[int, ...] = (0,),
        cwd: Path | None = None,
        entree: str | None = None,
        delai: int = DELAI,
        verifier: Callable[[str], str | None] | None = None,
        langue: str | None = None,
        hote: bool = False,
    ) -> Resultat:
        """Lance une commande, la juge, et garde toute sa sortie dans le journal."""
        journal = self.campagne.journal(nom)
        journal.parent.mkdir(parents=True, exist_ok=True)
        # `hote` : un outil du banc (uv, la suite tests_e2e), qui tourne avec
        # l'environnement de la machine et non avec celui du poste simulé.
        env = dict(os.environ) if hote else {**self.env}
        env["DSOXLAB_LANG"] = langue or self.langue
        outil = shutil.which(argv[0]) if hote else None
        if outil:
            argv = [outil, *argv[1:]]
        debut = time.monotonic()
        code: int | None
        try:
            fini = subprocess.run(
                argv,
                cwd=cwd or self.home,
                env=env,
                input=entree if entree is not None else "",
                capture_output=True,
                text=True,
                timeout=delai,
                check=False,
            )
            code, sortie = fini.returncode, fini.stdout + fini.stderr
        except subprocess.TimeoutExpired as depasse:
            code = None
            partiel = [x.decode() if isinstance(x, bytes) else (x or "")
                       for x in (depasse.stdout, depasse.stderr)]
            sortie = "".join(partiel) + f"\n[délai de {delai} s dépassé]"
        except OSError as erreur:
            code, sortie = None, f"[lancement impossible : {erreur}]"
        duree = time.monotonic() - debut
        affichee = " ".join(argv).replace(str(self.home), "~")
        journal.write_text(
            f"$ {affichee}\n(cwd {cwd or self.home}, langue {env['DSOXLAB_LANG']})\n"
            f"[code {code}, {duree:.1f} s]\n\n{sortie}",
            encoding="utf-8",
        )
        raison = ""
        if code is None:
            raison = "la commande n'a pas rendu de code (délai ou lancement)"
        elif code not in codes:
            raison = f"code {code}, attendu {' ou '.join(map(str, codes))}"
        elif TRACE in sortie:
            raison = "une trace Python est sortie"
        elif verifier is not None:
            raison = verifier(sortie) or ""
        if couvre:
            self.campagne.couvertes.add(couvre)
        r = Resultat(
            nom=nom, commande=affichee, code=code, attendu=list(codes),
            ok=not raison, duree=duree, journal=str(journal), raison=raison, couvre=couvre,
        )
        self.campagne.noter(r)
        return r

    def dx(self, *args: str, couvre: str | None = None, **options: object) -> Resultat:
        """Une commande dsoxlab. `couvre` est déduit des premiers mots s'il manque."""
        if couvre is None:
            couvre = _commande_couverte(args)
        nom = options.pop("nom", None) or "dsoxlab " + " ".join(args)
        return self.executer(str(nom), [str(self.dsoxlab), *args], couvre=couvre, **options)  # type: ignore[arg-type]

    def sh(self, nom: str, *argv: str, **options: object) -> Resultat:
        """Une commande hors dsoxlab : le geste de l'apprenant, ou une vérification."""
        return self.executer(nom, list(argv), **options)  # type: ignore[arg-type]

    def _ssh(self, hote: str, script: str) -> list[str]:
        # `LogLevel=ERROR` : sans lui, « Warning: Permanently added … » se
        # mêle à la valeur lue, et `hostname -f` ne vaut plus le nom attendu
        # alors qu'il est juste (vu le 2026-12-02).
        return ["ssh", "-F", str(self.ssh_config), "-o", "BatchMode=yes",
                "-o", "ConnectTimeout=15", "-o", "LogLevel=ERROR", hote, script]

    def sur(self, hote: str, script: str, nom: str, **options: object) -> Resultat:
        """Une commande sur une machine du catalogue, par le ssh_config de dsoxlab."""
        return self.sh(nom, *self._ssh(hote, script), **options)

    def attendre_ssh(self, hote: str, nom: str, delai: int = 240) -> Resultat:
        """Attend qu'une machine réponde en SSH, puis enregistre l'étape.

        `infra start` rend la main dès que la machine est démarrée, sans
        attendre SSH, et le dit (« dsoxlab infra status dit quand elles
        répondent »). Tester trois secondes après mesurait le démarrage du
        noyau, pas dsoxlab.
        """
        fin = time.monotonic() + delai
        while time.monotonic() < fin:
            essai = subprocess.run(
                self._ssh(hote, "true"), env=self.env, cwd=self.home,
                capture_output=True, text=True, timeout=30, check=False,
            )
            if essai.returncode == 0:
                break
            time.sleep(5)
        return self.sur(hote, "true", nom)


#: Les groupes de commandes : leurs sous-commandes se couvrent séparément.
GROUPES = {"catalog", "completion", "config", "infra", "instructor", "logs", "new", "vm"}


def _commande_couverte(args: tuple[str, ...]) -> str:
    mots = [a for a in args if not a.startswith("-")]
    if not mots:
        return ""
    if mots[0] in GROUPES and len(mots) > 1:
        return f"{mots[0]} {mots[1]}"
    return mots[0]


# ── Vérifications ─────────────────────────────────────────────────────────────


def a_plat(texte: str) -> str:
    """Le texte sans ses retours à la ligne ni ses espaces répétés.

    Rich coupe les lignes à la largeur du terminal : « dsoxlab infra status »
    peut arriver en deux morceaux, et une recherche brute conclut alors à
    l'absence d'une phrase bien affichée (vu sur main le 2026-12-02).
    """
    return " ".join(texte.split())


def contient(*fragments: str) -> Callable[[str], str | None]:
    def verifier(sortie: str) -> str | None:
        plat = a_plat(sortie)
        manquants = [f for f in fragments if a_plat(f) not in plat]
        return f"la sortie ne contient pas : {manquants}" if manquants else None

    return verifier


def json_ou(predicat: Callable[[object], str | None]) -> Callable[[str], str | None]:
    def verifier(sortie: str) -> str | None:
        try:
            document = json.loads(sortie)
        except ValueError:
            return "la sortie n'est pas un document JSON seul"
        return predicat(document)

    return verifier


def _document_de(genres: tuple[str, ...]) -> Callable[[object], str | None]:
    """Un document `course --json` / `challenge --json` : schéma 1, un genre, du Markdown."""
    def predicat(document: object) -> str | None:
        if not isinstance(document, dict):
            return "le document n'est pas un objet JSON"
        if document.get("schema") != 1:
            return f"schema {document.get('schema')!r}, 1 attendu"
        if document.get("kind") not in genres:
            return f"kind {document.get('kind')!r}, {genres} attendu"
        if not isinstance(document.get("markdown"), str) or not document["markdown"].strip():
            return "le Markdown du document est vide"
        return None

    return predicat


def check_json(*, ok: bool, criteres: dict[str, str] | None = None) -> Callable[[str], str | None]:
    def predicat(document: object) -> str | None:
        if not isinstance(document, dict) or not isinstance(document.get("check"), dict):
            return "pas de clé « check » dans le JSON"
        check = document["check"]
        if bool(check.get("ok")) is not ok:
            return f"check.ok vaut {check.get('ok')}, attendu {ok} (score {check.get('score')})"
        for ident, etat in (criteres or {}).items():
            trouves = {c.get("id"): c.get("state") for c in check.get("criteria") or []}
            if trouves.get(ident) != etat:
                return f"critère {ident} : {trouves.get(ident)}, attendu {etat}"
        return None

    return json_ou(predicat)


def domaines_presents(provider: str) -> set[str]:
    if provider == "kvm":
        sortie = subprocess.run(
            ["virsh", "-c", "qemu:///system", "list", "--all", "--name"],
            capture_output=True, text=True, check=False,
        ).stdout
        return {ligne.strip() for ligne in sortie.splitlines() if ligne.strip()}
    sortie = subprocess.run(
        ["incus", "list", "-c", "n", "-f", "csv"], capture_output=True, text=True, check=False
    ).stdout
    return {ligne.strip() for ligne in sortie.splitlines() if ligne.strip()}


def nom_de_ressource(provider: str, fqdn: str) -> str:
    # Incus refuse les points dans un nom d'instance : le template les remplace.
    return fqdn if provider == "kvm" else fqdn.replace(".", "-")


# ── Préalables ────────────────────────────────────────────────────────────────


def providers_disponibles() -> list[str]:
    trouves = []
    if (
        Path("/dev/kvm").exists()
        and shutil.which("virsh")
        and subprocess.run(["virsh", "-c", "qemu:///system", "version"],
                           capture_output=True, check=False).returncode == 0
    ):
        trouves.append("kvm")
    if shutil.which("incus") and subprocess.run(
        ["incus", "info"], capture_output=True, check=False
    ).returncode == 0:
        trouves.append("incus")
    return trouves


def prealables(providers: list[str]) -> list[str]:
    manques = []
    for binaire in ("uv", "git", "ssh", "terraform", "docker"):
        if not shutil.which(binaire):
            manques.append(f"{binaire} introuvable")
    if shutil.which("docker") and subprocess.run(
        ["docker", "info"], capture_output=True, check=False
    ).returncode != 0:
        manques.append("Docker ne répond pas")
    if not providers:
        manques.append("ni KVM ni Incus utilisable : aucun lab vm ne peut se jouer")
    routes = subprocess.run(["ip", "route"], capture_output=True, text=True, check=False).stdout
    if CIDR.rsplit(".", 1)[0] + "." in routes:
        manques.append(f"le réseau {CIDR} est déjà routé sur cette machine")
    for provider in providers:
        restes = {nom_de_ressource(provider, h) for h in (CIBLE, TEMOIN, OPTION, f"{JETABLE}.lab")}
        deja = restes & domaines_presents(provider)
        if deja:
            manques.append(f"{provider} porte déjà {sorted(deja)} : un essai précédent n'a pas été nettoyé")
    with socket.socket() as s:
        if s.connect_ex(("127.0.0.1", 18380)) == 0:
            manques.append("le port 18380, celui du service du lab shell-service, est déjà pris")
    return manques


def etat_du_depot() -> tuple[str, bool, str]:
    commit = subprocess.run(
        ["git", "-C", str(RACINE), "rev-parse", "HEAD"], capture_output=True, text=True, check=True
    ).stdout.strip()
    sale = subprocess.run(
        ["git", "-C", str(RACINE), "status", "--porcelain", "--untracked-files=no"],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    texte = (RACINE / "pyproject.toml").read_text(encoding="utf-8")
    version = re.search(r'^version = "([^"]+)"', texte, re.MULTILINE)
    return commit, not sale, version.group(1) if version else "?"


# ── Les phases ────────────────────────────────────────────────────────────────


def phase_installation(p: Poste, version: str) -> str | None:
    """Construit la roue et l'installe par `uv tool install`. Rend son empreinte."""
    print("\n== Installation depuis la roue", flush=True)
    roue_dir = p.campagne.dossier / "roue"
    r = p.sh("construire la roue", "uv", "build", "--wheel", "-o", str(roue_dir),
             cwd=RACINE, delai=600, hote=True)
    roues = sorted(roue_dir.glob("dsoxlab-*.whl"))
    if not r.ok or not roues:
        return None
    roue = roues[-1]
    empreinte = hashlib.sha256(roue.read_bytes()).hexdigest()
    # uv vient de la machine, mais installe dans le HOME du poste : son chemin
    # absolu, l'environnement du poste.
    uv = shutil.which("uv") or "uv"
    r = p.sh("uv tool install de la roue", uv, "tool", "install", str(roue), delai=900)
    if not r.ok:
        return None
    absent = p.ansible_dans_le_path()
    p.campagne.noter(Resultat(
        nom="aucun Ansible dans le PATH du poste", commande="which ansible-*", code=0,
        attendu=[0], ok=not absent, duree=0, journal="",
        raison=f"présents : {absent} ; le test ne mesure plus un poste neuf" if absent else "",
    ))
    p.dx("--version", couvre="", verifier=contient(version))
    return empreinte


def commandes_de_l_outil(p: Poste) -> set[str]:
    """L'arbre des commandes de la roue installée, lu par son propre interpréteur."""
    python = p.home / ".local" / "share" / "uv" / "tools" / "dsoxlab" / "bin" / "python"
    code = (
        "import json, typer\n"
        "from dsoxlab.cli import app\n"
        "racine = typer.main.get_command(app)\n"
        "out = []\n"
        "for nom, c in racine.commands.items():\n"
        "    sous = getattr(c, 'commands', None)\n"
        "    out += [f'{nom} {s}' for s in sous] if sous else [nom]\n"
        "print(json.dumps(sorted(out)))\n"
    )
    fini = subprocess.run([str(python), "-c", code], capture_output=True, text=True,
                          env=p.env, check=False)
    try:
        return set(json.loads(fini.stdout))
    except ValueError:
        return set()


def phase_hors_catalogue(p: Poste) -> None:
    print("\n== Hors de tout catalogue", flush=True)
    p.dx("--help", couvre="")
    p.dx("fullhelp")
    p.dx("doctor", verifier=contient("dsoxlab demo"))
    p.dx("doctor", "--json", verifier=json_ou(lambda d: None))
    p.dx("catalog", "list")
    p.dx("catalog", "list", "--json", verifier=json_ou(lambda d: None))
    p.dx("completion", "show", "--shell", "bash", verifier=contient("dsoxlab"))
    p.dx("completion", "install")
    p.dx("install")
    p.dx("vm", "list")
    p.dx("infra", "origin", "--all", "--json", verifier=json_ou(lambda d: None))
    # La fenêtre Ressources (#443) : trois sources, chacune avec un état de
    # mesure ; une sonde muette se dit « not_measured », jamais vide.
    p.dx("infra", "resources")
    p.dx("infra", "resources", "--json", verifier=json_ou(
        lambda d: None if isinstance(d, dict) and d.get("schema") == 1
        and {s.get("type") for s in d.get("sources", [])} == {"kvm", "incus", "docker"}
        and all(s.get("status") in ("measured", "absent", "not_measured") for s in d["sources"])
        else "inventaire sans ses trois sources ou sans état de mesure"))
    p.dx("support", "--json", verifier=json_ou(lambda d: None))
    p.dx("support", "--engine", "--issue", "--print", "--yes", verifier=contient("https://"))
    p.dx("list-labs", verifier=contient("dsoxlab demo"),
         nom="dsoxlab list-labs (aucun catalogue)")


def phase_demo(p: Poste) -> None:
    print("\n== Catalogue de démonstration", flush=True)
    p.dx("demo")
    demo = p.home / ".local" / "share" / "dsoxlab" / "demo"
    p.dx("check", "premiers-pas", cwd=demo, codes=(1,))
    p.dx("scores", cwd=demo)
    p.dx("clean", "premiers-pas", "--yes", cwd=demo)
    p.sh("suite tests_e2e (le lab de démonstration de bout en bout)",
         "uv", "run", "--project", str(RACINE), "pytest", "tests_e2e", "-q",
         "-p", "no:cacheprovider", cwd=RACINE, delai=1200, hote=True)


def _meta() -> str:
    # Le catalogue déclare toujours les deux providers locaux, quels que soient
    # ceux que cette campagne joue : c'est `use --provider` qui choisit.
    candidats = "\n".join(f"    - {pr}" for pr in ("kvm", "incus"))
    sections = "\n".join(f"      - {lab}" for lab in LABS)
    return f"""# Catalogue de test de livraison, écrit par scripts/e2e-livraison.py.
schema_version: 1

repo:
  id: {CATALOGUE}
  category: e2e
  title: dsoxlab delivery test
  description: |
    Every dsoxlab command, played before a release.

infra:
  bootstrap: infra/socle.yaml
  provider:
{candidats}
  network: {RESEAU}
  cidr: {CIDR}
  hosts:
    - name: {CIBLE}
      distro: alma10
      ram_mb: 1536
    - name: {TEMOIN}
      distro: debian13
      ram_mb: 1024
  optional_hosts:
    - name: {OPTION}
      distro: debian13
      ram_mb: 1024

sections:
  - id: premiers-pas
    title: Delivery test
    description: The whole contract, end to end.
    labs:
{sections}
"""


def phase_catalogue(p: Poste) -> bool:
    print("\n== Catalogue de test : création, publication, installation", flush=True)
    atelier = p.campagne.dossier / "atelier"
    atelier.mkdir()
    if not p.dx("new", "catalog", CATALOGUE, "--in", str(atelier)).ok:
        return False
    source = atelier / CATALOGUE
    for lab in LABS:
        runtime = "vm" if lab.startswith("vm-") else "shell"
        p.dx("new", "lab", lab, "--runtime", runtime, cwd=source)
    # Le catalogue de test se pose par-dessus le squelette : ce que `new` a créé
    # et que le catalogue de test ne remplace pas reste tel quel.
    shutil.copytree(FIXTURE, source, dirs_exist_ok=True)
    (source / "meta.yml").write_text(_meta(), encoding="utf-8")
    p.dx("validate-structure", cwd=source)
    p.sh("publier le catalogue dans un dépôt git", "sh", "-c",
         "git init -q -b main && git add -A && git commit -q -m catalogue", cwd=source)
    if not p.dx("catalog", "add", f"file://{source}").ok:
        return False
    p.dx("catalog", "use", CATALOGUE)
    p.dx("catalog", "list", verifier=contient(CATALOGUE))
    p.dx("catalog", "update", CATALOGUE)
    return p.clone.is_dir()


def phase_contrat(p: Poste) -> None:
    print("\n== Lecture du catalogue et contexte", flush=True)
    c = p.clone
    p.dx("validate-structure", cwd=c)
    p.dx("validate-structure", "--json", cwd=c, verifier=json_ou(lambda d: None))
    p.dx("instructor", "audit", cwd=c)
    p.dx("instructor", "audit", "--json", cwd=c, verifier=json_ou(lambda d: None))
    p.dx("instructor", "audit", "--export", str(p.campagne.dossier / "audit.md"), cwd=c)
    p.dx("list-labs", cwd=c, verifier=contient(*LABS))
    p.dx("list-labs", "--long", "--all", cwd=c)
    p.dx("list-labs", "--json", cwd=c, verifier=json_ou(lambda d: None))
    p.dx("show", "vm-machine", cwd=c)
    p.dx("show", "shell-variante", "--json", cwd=c, verifier=json_ou(lambda d: None))
    # `use` filtre sur le champ `section` des labs (défaut : repo.category),
    # pas sur l'identifiant des sections du meta.yml.
    p.dx("use", "e2e/l1", cwd=c)
    p.dx("use", "e2e", cwd=c)
    p.dx("use", "--lang", "fr", cwd=c)
    _refus_et_erreurs(p)
    p.dx("guide", "vm-machine", "--print", cwd=c, verifier=contient("https://"))
    p.dx("course", "vm-machine", "--no-pager", cwd=c)
    p.dx("course", "vm-machine", "--section", "repondre", "--no-pager", cwd=c,
         verifier=contient("livraison"))
    p.dx("course", "vm-machine", "--prev", "--no-pager", cwd=c)
    p.dx("course", "vm-machine", "--next", "--no-pager", cwd=c)
    p.dx("course", "vm-machine", "--all", "--no-pager", cwd=c)
    p.dx("challenge", "vm-machine", "--no-pager", cwd=c, verifier=contient("/srv/e2e/reponse"))
    # Les documents que lit le plugin Zellij : un JSON seul, schéma 1, Markdown source.
    p.dx("course", "vm-machine", "--json", cwd=c, verifier=json_ou(_document_de(("course",))),
         nom="dsoxlab course vm-machine --json")
    p.dx("challenge", "vm-machine", "--json", cwd=c, verifier=json_ou(_document_de(("challenge",))),
         nom="dsoxlab challenge vm-machine --json")
    p.dx("progress", cwd=c)
    p.dx("next", cwd=c)
    _preferences_et_journaux(p)
    for commande in (("list-labs",), ("show", "vm-machine"), ("doctor",), ("progress",)):
        p.dx(*commande, cwd=c, langue="en", nom="dsoxlab " + " ".join(commande) + " (en)")


def _preferences_et_journaux(p: Poste) -> None:
    """Les préférences de l'utilisateur, les traces Ansible, et l'écran interactif.

    Tout se joue dans le HOME neuf du poste : une préférence posée ici ne touche
    jamais celle de la machine. `tui` ne se joue pas pour de vrai (il lui faut un
    terminal, et le plugin Zellij se vérifie dans une vraie session) : on joue ce
    que le harnais PEUT prouver, le refus net hors terminal.
    """
    c = p.clone
    cle = "interface.refresh_interval_seconds"
    p.dx("config", "show", cwd=c, verifier=contient(cle))
    p.dx("config", "show", "--json", cwd=c, verifier=json_ou(lambda d: None))
    p.dx("config", "get", cle, cwd=c, verifier=contient("60"), nom="config get, valeur par défaut")
    p.dx("config", "set", cle, "30", cwd=c)
    p.dx("config", "get", cle, cwd=c, verifier=contient("30"), nom="config get après set")
    p.dx("config", "set", cle, "abc", cwd=c, codes=(2,), nom="config set d'une valeur invalide refusé")
    p.dx("config", "get", cle, cwd=c, verifier=contient("30"),
         nom="une valeur invalide n'écrase pas la préférence")
    p.dx("config", "set", "lang", "en", cwd=c, codes=(2,), nom="config set d'une préférence inconnue refusé")
    p.dx("config", "reset", cle, cwd=c)
    p.dx("config", "get", cle, cwd=c, verifier=contient("60"), nom="config get après reset")
    p.dx("logs", "list", cwd=c)
    p.dx("logs", "list", "--json", cwd=c, verifier=json_ou(lambda d: None))
    p.dx("logs", "show", "trace-inconnue", cwd=c, codes=(2,), nom="logs show d'une trace inconnue refusé")
    # Sans terminal le refus vaut 2. Le poste de test n'a pas forcément Zellij :
    # l'un ou l'autre des deux messages prouve que `tui` refuse nettement.
    def refus_net(sortie: str) -> str | None:
        plat = a_plat(sortie)
        if any(a_plat(m) in plat for m in ("terminal interactif", "Zellij est absent")):
            return None
        return "ni « terminal interactif » ni « Zellij est absent » dans la sortie"

    p.dx("tui", cwd=c, codes=(2,), verifier=refus_net, nom="tui sans terminal refusé")


def _lire_une_trace(p: Poste, provider: str) -> None:
    """Après un provision, `logs list --json` rend un document valide.

    Ansible n'écrit une trace QUE sur échec (infra/ansible.py) : un provision
    réussi n'en laisse aucune, et l'exiger serait un faux rouge. Si une trace
    existe malgré tout, on la lit.
    """
    ids: list[str] = []

    def retenir(sortie: str) -> str | None:
        try:
            document = json.loads(sortie)
            ids.extend(str(trace["id"]) for trace in document["traces"])
        except (ValueError, KeyError, TypeError, AttributeError):
            return "logs list --json n'a pas rendu le JSON attendu"
        return None

    c = p.clone
    if p.dx("logs", "list", "--json", cwd=c, verifier=retenir,
            nom=f"logs list --json après provision ({provider})").ok and ids:
        p.dx("logs", "show", ids[0], "--lines", "20", cwd=c, nom=f"logs show d'une vraie trace ({provider})")


def _refus_et_erreurs(p: Poste) -> None:
    """Les saisies fausses : chacune sort en erreur et nomme le bon geste.

    Un refus qui ne dit pas quoi faire, ou un contexte écrit malgré le refus,
    laisse l'apprenant devant un catalogue qui a l'air vide.
    """
    c = p.clone
    contexte = c / ".dsoxlab-context.json"
    avant = contexte.read_text(encoding="utf-8") if contexte.is_file() else ""
    # L'identifiant d'une section du meta.yml n'est pas une section de labs.
    p.dx("use", "premiers-pas", cwd=c, codes=(1,), verifier=contient("e2e"),
         nom="use d'une section inconnue refusé")
    p.dx("use", "e2e/l9", cwd=c, codes=(1,), verifier=contient("l1"),
         nom="use d'un niveau inconnu refusé")
    p.dx("use", "incus", cwd=c, codes=(1,), verifier=contient("--provider incus"),
         nom="use d'un provider à la place d'une section refusé")
    p.dx("use", "--provider", "aws", cwd=c, codes=(1,), verifier=contient("kvm", "incus"),
         nom="use --provider inconnu refusé")
    apres = contexte.read_text(encoding="utf-8") if contexte.is_file() else ""
    p.campagne.noter(Resultat(
        nom="les refus de use n'écrivent pas le contexte", commande=str(contexte), code=0,
        attendu=[0], ok=apres == avant, duree=0, journal="",
        raison="" if apres == avant else f"contexte modifié : {apres!r}",
    ))
    # Un contexte devenu faux (le catalogue a renommé sa section) : `next`
    # doit renvoyer vers `use --reset`, pas vers une réinstallation.
    try:
        document = json.loads(avant) if avant else {}
    except ValueError:
        document = {}
    contexte.write_text(json.dumps({**document, "section": "ancienne"}), encoding="utf-8")
    p.dx("next", cwd=c, codes=(1,), verifier=lambda s: None if "use --reset" in a_plat(s)
         else "le message ne propose pas dsoxlab use --reset",
         nom="next sur un contexte périmé renvoie vers use --reset")
    p.dx("use", "--reset", cwd=c, nom="use --reset efface le contexte périmé")
    p.dx("next", cwd=c, nom="next après use --reset")
    p.dx("use", "e2e", cwd=c, nom="use e2e (après reset)")

    p.dx("show", "inexistant", cwd=c, codes=(1,), nom="show d'un lab inexistant refusé")
    p.dx("check", "inexistant", cwd=c, codes=(1,), nom="check d'un lab inexistant refusé")
    p.dx("run", "inexistant", cwd=c, codes=(1,), nom="run d'un lab inexistant refusé")

    # Un catalogue cassé doit faire échouer validate-structure, sinon la CI
    # d'un catalogue ne protège rien.
    casse = p.campagne.dossier / "catalogue-casse"
    shutil.copytree(c, casse, ignore=shutil.ignore_patterns(".git", ".dsoxlab*"))
    (casse / "labs" / "shell-variante" / "Makefile").write_text("all:\n", encoding="utf-8")
    (casse / "labs" / "vm-machine" / "challenge" / "tests" / "test_functional.py").unlink()
    p.dx("validate-structure", cwd=casse, codes=(1,),
         verifier=contient("Makefile", "test_functional.py"),
         nom="validate-structure refuse un catalogue cassé")

    # Le verrou : une commande qui écrit sort en 7 quand une autre le tient.
    import fcntl

    verrou = p.home / ".local" / "state" / "dsoxlab" / CATALOGUE / "dsoxlab.lock"
    verrou.parent.mkdir(parents=True, exist_ok=True)
    with verrou.open("a+") as tenu:
        fcntl.flock(tenu.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        p.dx("clean", "shell-variante", "--yes", cwd=c, codes=(7,),
             nom="une commande qui écrit sort en 7 sous un verrou tenu")
        p.dx("list-labs", cwd=c, nom="une commande qui lit passe sous un verrou tenu")
        fcntl.flock(tenu.fileno(), fcntl.LOCK_UN)


def phase_shell(p: Poste) -> None:
    print("\n== Labs shell : fixture, service Docker, challenge noté, variante", flush=True)
    c = p.clone
    travail = c / "labs" / "shell-service" / "challenge" / "work"
    conteneur = f"dsoxlab-{CATALOGUE}-web"
    if not p.dx("run", "shell-service", cwd=c).ok:
        return
    p.sh("le conteneur du service tourne", "docker", "inspect", "-f", "{{.State.Running}}",
         conteneur, verifier=contient("true"))
    p.dx("status", "shell-service", cwd=c)
    # Reprendre sans rien rejouer : le service du lab reste debout, intact.
    p.dx("resume", cwd=c, nom="dsoxlab resume (reconnexion sans préparation)")
    p.sh("resume n'arrête pas le service", "docker", "inspect", "-f", "{{.State.Running}}",
         conteneur, verifier=contient("true"))
    p.dx("check", "shell-service", cwd=c, codes=(1,))
    p.dx("scores", "--lab", "shell-service", "--ui", cwd=c,
         verifier=json_ou(lambda d: None if isinstance(d, dict) and d.get("schema") == 1
                          else "la vue des résultats n'a pas le schéma 1"),
         nom="dsoxlab scores --lab shell-service --ui")
    p.dx("submit", "shell-service", cwd=c, codes=(1,), nom="dsoxlab submit shell-service (non résolu)")
    (travail / "reponse.txt").write_text(f"{JETON}\n", encoding="utf-8")
    p.dx("check", "shell-service", "--json", cwd=c, verifier=check_json(ok=True))
    p.dx("submit", "shell-service", cwd=c)
    p.dx("scores", "--json", cwd=c, verifier=json_ou(lambda d: None))
    p.dx("reset", "shell-service", "--yes", cwd=c)
    p.sh("reset recrée le service", "docker", "inspect", "-f", "{{.State.Running}}",
         conteneur, verifier=contient("true"))
    p.dx("clean", "shell-service", "--yes", cwd=c)
    p.sh("clean arrête le service", "sh", "-c",
         f"docker ps -q --filter name={conteneur} | wc -l", verifier=contient("0"))
    # Après clean il n'y a plus rien à reprendre : refus net, code 2, rien de recréé.
    p.dx("resume", cwd=c, codes=(2,), nom="resume refusé après clean")

    variante = c / "labs" / "shell-variante" / "challenge" / "work"
    if p.dx("run", "shell-variante", cwd=c).ok:
        (variante / "reponse.txt").write_text("variante\n", encoding="utf-8")
        p.dx("check", "shell-variante", cwd=c)
        p.dx("clean", "shell-variante", "--yes", cwd=c)


def phase_vm(p: Poste, provider: str, premier: bool = True) -> None:
    print(f"\n== Machines sur {provider}", flush=True)
    c = p.clone
    p.dx("use", "--provider", provider, cwd=c)
    # Sur un HOME neuf, il manque les collections du catalogue : 9. Le second
    # provider hérite de ce que --fix a posé pour le premier (les collections
    # vivent dans le HOME) : il doit déjà sortir en 0.
    p.dx("doctor", "--strict", cwd=c, codes=(9,) if premier else (0,),
         nom=f"doctor --strict avant --fix ({provider})")
    p.dx("doctor", "--fix", "--yes", cwd=c, delai=900, nom=f"doctor --fix --yes ({provider})")
    p.dx("doctor", "--strict", cwd=c, nom=f"doctor --strict après --fix ({provider})")
    p.dx("instructor", "bootstrap", cwd=c, nom=f"instructor bootstrap, clé déjà posée ({provider})")
    p.dx("doctor", "--json", cwd=c, verifier=json_ou(lambda d: None))
    _demarrage_a_froid(p, provider)
    if not p.dx("provision", cwd=c, delai=DELAI_INFRA, nom=f"provision ({provider})").ok:
        return
    _lire_une_trace(p, provider)
    # Le provision complet monte enfin le témoin, et lui pose le socle.
    machines(p, provider, f"provision a monté le témoin ({provider})",
             presentes=(CIBLE, TEMOIN), absentes=(OPTION,))
    for hote in (CIBLE, TEMOIN):
        p.sur(hote, "test -e /etc/dsoxlab-e2e/socle",
              f"le socle est posé sur {hote} après provision ({provider})")
    p.dx("infra", "status", cwd=c)
    p.dx("infra", "status", "--json", cwd=c, verifier=json_ou(lambda d: None))
    p.dx("status", cwd=c)
    p.dx("ssh", CIBLE, cwd=c)
    p.dx("infra", "origin", nom_de_ressource(provider, CIBLE), "--provider", provider,
         verifier=contient(CATALOGUE))
    p.dx("provision", cwd=c, delai=DELAI_INFRA, nom=f"provision rejoué ({provider})")
    p.dx("provision", "--host", CIBLE, cwd=c, delai=DELAI_INFRA)
    p.dx("provision", "--bootstrap", cwd=c, delai=DELAI_INFRA)
    p.dx("provision", "--prune", cwd=c, delai=DELAI_INFRA)
    p.sur(CIBLE, "hostname -f", f"le FQDN de {CIBLE} n'est pas doublé ({provider})",
          verifier=lambda s: None if s.strip() == CIBLE else f"hostname -f : {s.strip()}")

    _lab_machine(p, provider)
    _lab_option(p, provider)

    print(f"\n== Arrêt et reprise des machines ({provider})", flush=True)
    p.dx("infra", "pause", "--all", cwd=c)
    p.dx("infra", "start", "--all", cwd=c, nom="dsoxlab infra start --all (après pause)")
    p.dx("infra", "stop", "--all", cwd=c, delai=600)
    p.dx("infra", "start", "--all", cwd=c, delai=600, nom="dsoxlab infra start --all (après stop)")
    # Juste après la reprise, la machine démarre encore : 1 est la bonne
    # réponse tant qu'elle ne répond pas, et le conseil doit alors nommer
    # `infra status`, pas `status` (défaut trouvé le 2026-12-02).
    p.dx("infra", "status", cwd=c, codes=(0, 1),
         verifier=lambda s: None if "Seulement" not in s or "dsoxlab infra status" in a_plat(s)
         else "l'hôte ne répond pas et le conseil ne nomme pas dsoxlab infra status",
         nom=f"infra status juste après la reprise ({provider})")
    p.attendre_ssh(CIBLE, f"{CIBLE} répond après la reprise ({provider})")

    print(f"\n== VM jetable ({provider})", flush=True)
    if p.dx("vm", "create", JETABLE, "--distro", "debian13", "--ram", "1024",
            "--provider", provider, delai=DELAI_INFRA).ok:
        p.dx("vm", "list", verifier=contient(JETABLE))
        p.dx("vm", "ssh", JETABLE)
    p.dx("vm", "destroy", JETABLE, "--yes", delai=600)

    print(f"\n== Destruction ({provider})", flush=True)
    p.dx("destroy", "--host", CIBLE, "--yes", cwd=c, delai=DELAI_INFRA)
    p.dx("destroy", "--yes", cwd=c, delai=DELAI_INFRA, nom=f"destroy ({provider})")
    restes = {nom_de_ressource(provider, h) for h in (CIBLE, TEMOIN, OPTION, f"{JETABLE}.lab")}
    deja = restes & domaines_presents(provider)
    p.campagne.noter(Resultat(
        nom=f"plus aucune machine du test sur {provider}", commande="liste des machines",
        code=0, attendu=[0], ok=not deja, duree=0, journal="",
        raison=f"restent : {sorted(deja)}" if deja else "",
    ))


def machines(
    p: Poste, provider: str, nom: str, *,
    presentes: tuple[str, ...] = (), absentes: tuple[str, ...] = (),
) -> bool:
    """Note une étape qui compare les machines réelles à celles attendues."""
    sur_place = domaines_presents(provider)
    manquent = [h for h in presentes if nom_de_ressource(provider, h) not in sur_place]
    en_trop = [h for h in absentes if nom_de_ressource(provider, h) in sur_place]
    raison = "; ".join(
        x for x in (f"absentes : {manquent}" if manquent else "",
                    f"présentes à tort : {en_trop}" if en_trop else "") if x
    )
    p.campagne.noter(Resultat(
        nom=nom, commande="liste des machines", code=0, attendu=[0], ok=not raison,
        duree=0, journal="", raison=raison,
    ))
    return not raison


def _demarrage_a_froid(p: Poste, provider: str) -> None:
    """`start` d'un lab à hôte optionnel sur une infrastructure vierge.

    Le parcours d'un apprenant qui suit l'énoncé sans jamais taper
    `provision` : `start` ne monte que les hôtes du lab. Deux défauts vivaient
    là sans qu'aucun test les voie : le socle visait aussi les hôtes communs
    jamais montés, et `destroy --optional-hosts` créait ces mêmes hôtes au
    lieu de ne rien toucher (vus par un catalogue le 2026-12-02).
    """
    print(f"\n== start sur une infrastructure vierge ({provider})", flush=True)
    c = p.clone
    if not p.dx("start", "vm-option", cwd=c, delai=DELAI_INFRA,
                nom=f"start vm-option sur une infra vierge ({provider})").ok:
        return
    machines(p, provider, f"start n'a monté que les hôtes du lab ({provider})",
             presentes=(CIBLE, OPTION), absentes=(TEMOIN,))
    for hote in (CIBLE, OPTION):
        p.sur(hote, "test -e /etc/dsoxlab-e2e/socle",
              f"le socle est posé sur {hote} par start ({provider})")
    p.sur(OPTION, "test -e /etc/dsoxlab-e2e/option",
          f"le setup a joué sur l'hôte optionnel ({provider})")
    p.dx("check", "vm-option", cwd=c, codes=(1,), nom=f"check vm-option à froid, non résolu ({provider})")
    p.sur(OPTION, "sudo sh -c 'mkdir -p /srv/e2e && echo option > /srv/e2e/option'",
          f"l'apprenant écrit sur l'hôte optionnel, à froid ({provider})")
    p.dx("check", "vm-option", cwd=c, nom=f"check vm-option à froid, résolu ({provider})")
    p.dx("clean", "vm-option", "--yes", cwd=c, delai=DELAI_INFRA,
         nom=f"clean vm-option à froid ({provider})")
    p.dx("destroy", "--optional-hosts", "--yes", cwd=c, delai=DELAI_INFRA,
         nom=f"destroy --optional-hosts à froid ({provider})")
    machines(p, provider, f"destroy --optional-hosts n'a créé aucun hôte commun ({provider})",
             presentes=(CIBLE,), absentes=(OPTION, TEMOIN))


def _lab_machine(p: Poste, provider: str) -> None:
    print(f"\n== Lab vm-machine : socle, collection, snapshot, critères ({provider})", flush=True)
    c = p.clone
    if provider != "kvm":
        # Seul kvm sait prendre un snapshot : un lab qui l'exige doit échouer
        # proprement, en 2, sans rien préparer à moitié.
        p.dx("run", "vm-machine", cwd=c, codes=(2,), delai=DELAI_INFRA,
             nom=f"run vm-machine refusé sans snapshot ({provider})")
        return
    if not p.dx("run", "vm-machine", cwd=c, delai=DELAI_INFRA).ok:
        return
    p.dx("status", "vm-machine", cwd=c)
    p.dx("check", "vm-machine", "--json", cwd=c, codes=(1,),
         verifier=check_json(ok=False, criteres={"machine": "satisfied", "travail": "unsatisfied"}))
    p.dx("hint", "vm-machine", cwd=c, entree="y\n", verifier=contient("livraison"))
    p.sur(CIBLE, "sudo sh -c 'mkdir -p /srv/e2e && echo livraison > /srv/e2e/reponse'",
          "l'apprenant écrit sa réponse sur la machine")
    p.dx("check", "vm-machine", "--json", cwd=c,
         verifier=check_json(ok=True, criteres={"machine": "satisfied", "travail": "satisfied"}))
    p.dx("check", "vm-machine", "--target", "cible", cwd=c)
    p.dx("submit", "vm-machine", cwd=c)
    p.dx("scores", cwd=c)
    p.dx("scores", "--lab", "vm-machine", "--json", cwd=c, verifier=json_ou(lambda d: None))
    p.dx("progress", "--json", cwd=c, verifier=json_ou(lambda d: None))
    p.dx("next", "--json", cwd=c, verifier=json_ou(lambda d: None))
    p.dx("export", "--out", str(p.campagne.dossier / f"export-{provider}.json"), "--force", cwd=c)
    p.dx("export", "--lab", "vm-machine", cwd=c, verifier=json_ou(lambda d: None))
    p.dx("login", "--no-browser", cwd=c, codes=(1, 2), nom="dsoxlab login (aucun portail déclaré)")
    p.dx("push", "--dry-run", cwd=c, codes=(0, 1, 2), nom="dsoxlab push --dry-run (aucun portail)")
    # Sans portail déclaré, `logout` refuse comme `login`, en le disant : il
    # n'y a aucune session possible. Le chemin d'une vraie déconnexion exige
    # un portail, que ce banc n'a pas.
    p.dx("logout", cwd=c, codes=(1,), verifier=contient("dsoxlab export"),
         nom="dsoxlab logout (aucun portail déclaré)")
    p.dx("reset", "vm-machine", "--yes", cwd=c, delai=DELAI_INFRA)
    p.sur(CIBLE, "test ! -e /srv/e2e/reponse && test -e /etc/dsoxlab-e2e/setup",
          "reset ramène la machine au snapshot puis rejoue le setup")
    p.dx("clean", "vm-machine", "--yes", cwd=c, delai=DELAI_INFRA)
    p.sur(CIBLE, "test ! -e /etc/dsoxlab-e2e/setup", "clean défait le setup")


def _lab_option(p: Poste, provider: str) -> None:
    print(f"\n== Lab vm-option : hôte optionnel sur une infra montée ({provider})", flush=True)
    c = p.clone
    # `run`, ici, et pas `start` : le démarrage à froid a déjà joué `start`.
    if not p.dx("run", "vm-option", cwd=c, delai=DELAI_INFRA).ok:
        return
    machines(p, provider, f"run a monté l'hôte optionnel ({provider})",
             presentes=(CIBLE, TEMOIN, OPTION))
    p.sur(OPTION, "test -e /etc/dsoxlab-e2e/socle",
          f"le socle est posé sur l'hôte optionnel monté par run ({provider})")
    p.sur(OPTION, "hostname -f", f"le FQDN de {OPTION} n'est pas doublé ({provider})",
          verifier=lambda s: None if s.strip() == OPTION else f"hostname -f : {s.strip()}")
    p.dx("check", "vm-option", cwd=c, codes=(1,))
    p.sur(OPTION, "sudo sh -c 'mkdir -p /srv/e2e && echo option > /srv/e2e/option'",
          "l'apprenant écrit sur l'hôte optionnel")
    p.dx("check", "vm-option", cwd=c)
    p.dx("clean", "vm-option", "--yes", cwd=c, delai=DELAI_INFRA)
    p.dx("destroy", "--optional-hosts", "--yes", cwd=c, delai=DELAI_INFRA)
    machines(p, provider, f"destroy --optional-hosts n'a retiré que l'hôte optionnel ({provider})",
             presentes=(CIBLE, TEMOIN), absentes=(OPTION,))


def phase_menage(p: Poste) -> None:
    print("\n== Ménage du catalogue", flush=True)
    p.dx("use", "--reset", cwd=p.clone)
    p.dx("catalog", "remove", CATALOGUE, entree="y\n")
    p.dx("catalog", "list", verifier=lambda s: f"{CATALOGUE} encore listé" if CATALOGUE in s else None,
         nom="dsoxlab catalog list (après remove)")


# ── Statut GitHub ─────────────────────────────────────────────────────────────

#: Le statut que le workflow Release exige sur le commit tagué.
CONTEXTE_STATUT = "dsoxlab/livraison"


def poser_statut(commit: str, verdict: dict[str, object]) -> str | None:
    """Pose le statut vert sur le commit dans GitHub. Rend l'erreur, ou None.

    C'est le verrou qu'un hook local contourné ne lève pas : le job
    « delivery-test » du workflow Release refuse de construire sans lui.
    """
    gh = shutil.which("gh")
    if gh is None:
        return "gh introuvable : le statut n'a pas pu être posé"
    etapes = verdict.get("etapes")
    nombre = len(etapes) if isinstance(etapes, list) else 0
    providers = verdict.get("providers")
    noms = ", ".join(map(str, providers)) if isinstance(providers, list) else ""
    description = f"{nombre} étapes vertes, providers {noms}"[:140]
    fini = subprocess.run(
        [gh, "api", "--method", "POST", f"repos/{{owner}}/{{repo}}/statuses/{commit}",
         "-f", "state=success", "-f", f"context={CONTEXTE_STATUT}",
         "-f", f"description={description}"],
        cwd=RACINE, capture_output=True, text=True, check=False,
    )
    if fini.returncode != 0:
        return (fini.stderr or fini.stdout).strip()[:300] or f"gh api a rendu {fini.returncode}"
    return None


# ── Programme ─────────────────────────────────────────────────────────────────


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--providers", help="kvm,incus (défaut : ceux qui répondent)")
    parser.add_argument("--garder", action="store_true", help="garder le HOME de test")
    parser.add_argument("--sans-statut", action="store_true",
                        help="ne pas poser le statut GitHub, même sur un verdict vert")
    parser.add_argument("--sans-vm", action="store_true",
                        help="mise au point : aucune machine ; le verdict est partiel et refusé")
    args = parser.parse_args()

    disponibles = providers_disponibles()
    providers = args.providers.split(",") if args.providers else disponibles
    if args.sans_vm:
        providers = []
    inconnus = [pr for pr in providers if pr not in disponibles]
    if inconnus:
        print(f"Provider indisponible sur cette machine : {inconnus}")
        return 2
    manques = [m for m in prealables(providers) if not (args.sans_vm and "ni KVM" in m)]
    if manques:
        print("La machine ne permet pas le test :\n  - " + "\n  - ".join(manques))
        return 2

    commit, propre, version = etat_du_depot()
    horodatage = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    dossier = ETAT / f"{version}-{commit[:12]}-{horodatage}"
    dossier.mkdir(parents=True)
    campagne = Campagne(dossier)
    p = Poste(campagne)
    print(f"Test de livraison de dsoxlab {version} ({commit[:12]}"
          f"{'' if propre else ', arbre modifié'}), providers {providers}")
    print(f"Journal : {dossier / 'journal'}")

    debut = time.monotonic()
    empreinte = phase_installation(p, version)
    attendues: set[str] = set()
    if empreinte:
        attendues = commandes_de_l_outil(p)
        phase_hors_catalogue(p)
        phase_demo(p)
        if phase_catalogue(p):
            phase_contrat(p)
            phase_shell(p)
            for rang, provider in enumerate(providers):
                try:
                    phase_vm(p, provider, premier=rang == 0)
                finally:
                    # Quoi qu'il arrive, ne rien laisser tourner sur la machine.
                    p.dx("destroy", "--yes", cwd=p.clone, delai=DELAI_INFRA, couvre="",
                         codes=(0, 1, 2, 4, 5, 6), nom=f"destroy de sûreté ({provider})")
                    p.dx("vm", "destroy", JETABLE, "--yes", couvre="", codes=(0, 1, 2, 4),
                         nom=f"vm destroy de sûreté ({provider})")
            phase_menage(p)

    manquantes = sorted(attendues - campagne.couvertes) if attendues else ["(arbre illisible)"]
    ok = (bool(empreinte) and not campagne.echecs and not manquantes and propre
          and bool(providers))
    verdict = {
        "version": version,
        "commit": commit,
        "arbre_propre": propre,
        "roue_sha256": empreinte,
        "date": datetime.now(UTC).isoformat(timespec="seconds"),
        "duree_s": round(time.monotonic() - debut),
        "providers": providers,
        "ok": ok,
        "commandes_attendues": sorted(attendues),
        "commandes_non_jouees": manquantes,
        "echecs": [r.nom for r in campagne.echecs],
        "etapes": [asdict(r) for r in campagne.resultats],
        "journal": str(dossier / "journal"),
    }
    texte = json.dumps(verdict, ensure_ascii=False, indent=2)
    (dossier / "verdict.json").write_text(texte, encoding="utf-8")
    (ETAT / f"verdict-{version}.json").write_text(texte, encoding="utf-8")
    if not args.garder and ok:
        shutil.rmtree(p.home, ignore_errors=True)

    print(f"\n{len(campagne.resultats)} étapes, {len(campagne.echecs)} en échec, "
          f"{len(attendues)} commandes attendues, {len(manquantes)} non jouées.")
    for nom in manquantes:
        print(f"  non jouée : {nom}")
    if not propre:
        print("  arbre modifié : ce verdict ne peut pas autoriser un tag.")
    if not providers:
        print("  aucune machine jouée : verdict partiel, il ne peut pas autoriser un tag.")
    print(f"Verdict : {ETAT / f'verdict-{version}.json'}")
    if ok and not args.sans_statut:
        erreur = poser_statut(commit, verdict)
        if erreur:
            print(f"\033[31mVerdict vert, mais le statut {CONTEXTE_STATUT} n'a pas été posé "
                  f"sur {commit[:12]} :\033[0m {erreur}\n"
                  "Le workflow Release refusera ce tag. Le commit est-il sur GitHub ?")
            return 1
        print(f"Statut {CONTEXTE_STATUT} posé sur {commit[:12]} : le workflow Release l'exige.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
