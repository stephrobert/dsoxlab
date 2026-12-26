"""Point d'entrée CLI — dsoxlab.

Usage:
    dsoxlab use linux/l1
    dsoxlab list-labs
    dsoxlab show <id>
    dsoxlab run <id>
    dsoxlab check <id>
    dsoxlab reset <id>
    dsoxlab clean <id>
    dsoxlab validate-structure
    dsoxlab doctor
    dsoxlab quit

Convention de ce module : un ``except`` qui a déjà rendu la cause en une phrase
traduite (``error(...)``) sort par ``raise typer.Exit(n) from None``. Le ``from
None`` n'est pas un raccourci, c'est l'affirmation que la cause a été dite à
l'utilisateur, et qu'un chaînage d'exceptions n'ajouterait qu'une trace Python
au-dessus d'un message déjà écrit pour lui. Partout ailleurs, on chaîne.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import TYPE_CHECKING, Annotated, Any

import typer

from ..exit_codes import ExitCode
from ..i18n import _
from ..infra.pont import (
    NomDePontTropLong,
    reseau_raccourci,
    verifier_nom_de_pont,
)
from ..interrupt import (
    Interrupted,
    Stage,
    interruptible,
)
from ..models import RepoMetadata
from ..reporting import (
    console,
    error,
    info,
    success,
    warn,
)
from ._barres import (
    _run_terraform_init_with_spinner,
    _run_terraform_with_progress,
)
from ._commun import (
    LabHomeOption,
    _interrompu,
    _read_repo,
    _require_provider,
    _root,
    _verrou,
)
from ._socle import app

if TYPE_CHECKING:  # pragma: no cover - import de typage seulement
    # Importé ici et pas au chargement : `infra.terraform` tire le wrapper
    # subprocess et la lecture du state, dont une commande qui ne
    # provisionne pas n'a aucun besoin.
    from ..infra.terraform import ProvisionResult

from ._validation import _undefine_command

logger = logging.getLogger(__name__)



@app.command("provision", help=_("cmd_provision_help"))
def provision(
    ctx: typer.Context,
    host: Annotated[list[str] | None, typer.Option(
        "--host",
        help=_("opt_provision_host"),
    )] = None,
    rejouer_le_socle: Annotated[bool, typer.Option(
        "--bootstrap",
        help=_("opt_provision_bootstrap"),
    )] = False,
    elaguer: Annotated[bool, typer.Option(
        "--prune",
        help=_("opt_provision_prune"),
    )] = False,
    lab_home: LabHomeOption = None,
) -> None:
    """Lance terraform apply sur le provider courant avec progress bar."""
    root = _root(lab_home)
    # Le verrou est pris avant même de lire le contrat : ce qui suit interroge
    # l'hyperviseur, puis écrit le state Terraform. Un `destroy` lancé dans un
    # autre terminal pendant le scan des machines orphelines rendrait ce scan
    # faux au moment où on s'en sert.
    ctx.call_on_close(_verrou(root, "provision").release)
    provisionner(
        root,
        host=list(host) if host else None,
        rejouer_le_socle=rejouer_le_socle,
        elaguer=elaguer,
    )


def provisionner(
    root: Path, *, host: list[str] | None = None, rejouer_le_socle: bool = False,
    elaguer: bool = False,
) -> None:
    """Le corps de ``provision``, **sans verrou** : l'appelant choisit sa portée.

    Extrait pour que ``start`` puisse rejouer cette étape (issue #79). La
    commande, elle, tient le verrou jusqu'à sa fermeture ; ``start`` doit le
    rendre avant d'appeler ``run``, qui prend le sien — sans cette séparation, il
    sortirait en 7 sur son propre verrou.

    Lève des ``typer.Exit`` : cette fonction reste de la couche CLI, elle a déjà
    rendu la cause en une phrase traduite quand elle sort.
    """
    from ..infra import terraform as tf
    from ..infra.terraform import ProviderNotImplemented, TerraformNotInstalled

    repo_meta = _read_repo(root)
    if repo_meta is None:
        error(_("provision_no_meta", root=root))
        raise typer.Exit(1)

    provider = _require_provider(repo_meta)
    _refuser_ce_qui_echouerait_plus_tard(repo_meta, provider, elaguer=elaguer)
    info(_("provision_starting", provider=provider))
    targets = _cibles_terraform(repo_meta, provider, host)

    try:
        # Étape 1 : terraform init (peut télécharger ~50 MB de provider
        # au premier run). Spinner pour ne pas laisser l'utilisateur
        # croire que ça plante.
        _run_terraform_init_with_spinner(
            lambda cb: tf.init(repo_meta, on_event=cb)
        )
        # Étape 2 : terraform apply avec progress bar par ressource
        result = _run_terraform_with_progress(
            "provision",
            lambda cb: tf.apply(
                repo_meta, on_event=cb,
                targets=targets or None, target_hosts=list(host) if host else None,
            ),
        )
    except Interrupted as exc:
        # AVANT le `except Exception` : une interruption n'est pas un échec de
        # provisionnement, et sortir en 4 avec « provision failed » ferait
        # chercher une panne là où l'apprenant a simplement appuyé sur Ctrl-C.
        _interrompu(exc, "dsoxlab provision")
    except ProviderNotImplemented as exc:
        error(str(exc))
        raise typer.Exit(2) from None
    except TerraformNotInstalled as exc:
        error(str(exc))
        raise typer.Exit(3) from None
    except Exception as exc:  # noqa: BLE001 — message utilisateur direct
        error(_("provision_failed", error=str(exc)))
        # Terraform est exact mais opaque pour qui découvre l'outil. Quand la
        # cause est connue et le correctif tient en une ligne, on les donne
        # plutôt que de laisser l'apprenant chercher : c'est là qu'il est
        # bloqué, et c'est le seul moment où l'on peut l'affirmer sans risque
        # de fausse alerte.
        from ..services.doctor import explique_echec_provision, nom_du_pool

        # Le pool du dépôt, pas `default` supposé : une commande proposée qui
        # vise le mauvais pool échoue sous les yeux de qui la copie.
        connu = explique_echec_provision(
            str(exc), pool=nom_du_pool(repo_meta.infra),
        )
        if connu is not None:
            explication, commande = connu
            info(explication)
            info(f"  {commande}")
        raise typer.Exit(4) from None

    # Un bail DHCP refusé pendant l'apply se dit ici, à l'écran : confiné au
    # journal, l'hôte échouerait plus tard en « injoignable » sans que rien ne
    # relie l'échec à sa cause.
    for message in result.warnings:
        warn(message)

    # ICI, et pas plus bas : ce qui suit attend les hôtes en SSH et peut sortir
    # en 8, alors que les machines existent déjà (issue #345).
    _consigner_la_provenance(repo_meta, provider, result)

    ready_hosts = _hotes_a_attendre(result, host)
    avertissements_cloud_init, attente_depassee = _attendre_les_hotes(
        repo_meta, ready_hosts
    )

    # Les hôtes répondent, mais leur configuration a peut-être mal fini. Le dire
    # ici, à l'écran, et non dans un journal : c'est la seule occasion de relier
    # un paquet absent au provisionnement qui n'a pas pu l'installer.
    for message in avertissements_cloud_init:
        warn(message)

    _ecrire_le_fragment_ssh(repo_meta)

    if attente_depassee:
        from ..infra.inventory import EXIT_HOTES_INJOIGNABLES

        error(_("provision_incomplet"))
        info(_("provision_incomplet_suite"))
        raise typer.Exit(EXIT_HOTES_INJOIGNABLES)

    # Le socle du catalogue, s'il en déclare un. Ici et pas ailleurs : les hôtes
    # répondent (on vient de l'établir), l'inventaire existe, et le point de
    # reprise que `run` prendra ensuite inclura donc cette base — un `reset` de
    # lab ramènera à un cluster sain plutôt qu'à une machine nue.
    _poser_le_socle(repo_meta, ready_hosts, force=rejouer_le_socle)

    # Avec un ciblage, on annonce ce qui a été VÉRIFIÉ et sur quel total : dire
    # « 1 hôte prêt » sur un dépôt qui en déclare trois laisse croire que les
    # deux autres ont été jugés, alors qu'ils n'ont même pas été montés.
    if host:
        success(_(
            "provision_done_cible",
            count=len(ready_hosts), total=len(result.hosts),
        ))
    else:
        success(_("provision_done", count=len(result.hosts)))
    for fqdn, ip in sorted(result.hosts.items()):
        info(f"  {fqdn} → {ip}")


def _consigner_la_provenance(
    repo_meta: RepoMetadata, provider: str, result: object
) -> None:
    """Écrit dans l'index local d'où viennent les machines que l'apply a produites.

    Les machines retenues sont celles que les **sorties Terraform** portent :
    c'est la mesure la plus fiable sans interroger chaque provider, et une
    machine qui n'a pas été créée n'y figure pas. Consigner un hôte seulement
    parce qu'il est déclaré dans le `meta.yml` écrirait une trace fausse, du
    genre qui fait chercher une machine qui n'a jamais existé.

    LA RESSOURCE EST LA SOURCE, l'index n'en est que la copie consultable. On
    relit donc ce que le template vient de poser SUR la machine, plutôt que de
    recalculer une provenance de son côté : mesuré sur un provision réel, les
    deux calculs donnaient deux horodatages distants de vingt-neuf secondes et
    deux identifiants de provisionnement différents, si bien que la machine et
    l'index se contredisaient sur le moment où elle avait été créée. Un
    identifiant censé relier les machines d'un même apply ne reliait rien.

    Le gabarit ne sert donc que de repli, quand le provider ne rend rien — un
    hyperviseur muet, ou un provider sans métadonnées natives.

    Best-effort assumé : un index qui ne s'écrit pas ne doit pas faire échouer un
    provisionnement réussi. Il se reconstruit au prochain `provision`, et les
    métadonnées posées sur les ressources elles-mêmes, elles, sont déjà là.
    """
    from ..services import provenance as prov

    hotes = sorted(getattr(result, "hosts", {}) or {})
    if not hotes:
        return
    try:
        gabarit = prov.gabarits(repo_meta, provider=provider, ressources=hotes)
        origines = [
            prov.lire_sur_la_ressource(origine.resource, provider) or origine
            for origine in gabarit.values()
        ]
        from ..infra import terraform as tf

        origines = prov.avec_le_state(origines, tf.provider_dir(repo_meta))
        prov.enregistrer(prov.completer_les_uuid(origines), repo_meta.id)
    except (OSError, RuntimeError) as exc:
        logger.warning("could not record provenance: %s", exc)


def _ecrire_le_fragment_ssh(repo_meta: RepoMetadata) -> None:
    """Écrit l'inventaire et le fragment `ssh_config`, puis dit où il est.

    À CHAQUE provision, et non seulement quand des machines viennent d'être
    créées : relancer un provision sur une infrastructure déjà en place
    laissait sinon l'apprenant sans fragment, alors que c'est le moment où il
    en a besoin. Il doit refléter l'état courant, pas le delta du dernier
    `terraform apply`.
    """
    from ..infra.inventory import (
        build_inventory,
        read_terraform_outputs,
        ssh_config_include_present,
        user_ssh_config_path,
        write_ssh_config,
        write_user_ssh_config,
    )

    fragment = user_ssh_config_path(repo_meta)
    try:
        inv = build_inventory(
            repo_meta, terraform_outputs=read_terraform_outputs(repo_meta)
        )
        write_ssh_config(inv, repo_meta)
        write_user_ssh_config(inv, repo_meta)
    except (OSError, RuntimeError) as exc:
        # Un fragment manquant ne doit pas faire échouer un provision réussi.
        warn(_("ssh_fragment_failed", error=str(exc)))
    else:
        _ecrire_les_noms_dans_etc_hosts(inv, repo_meta)

    if not fragment.is_file():
        return
    if ssh_config_include_present():
        info(_("ssh_fragment_written", path=fragment))
    else:
        warn(_("ssh_fragment_no_include", path=fragment))


def _ecrire_les_noms_dans_etc_hosts(inv: dict[str, Any], repo_meta: RepoMetadata) -> None:
    """Rend les noms des machines résolvables par tous les outils du poste (#535).

    Le fragment SSH ne sert que `ssh` : sans ce bloc, `curl http://web1.lab`
    répond « Could not resolve host ». Un échec ne fait pas échouer le
    provision, qui a réussi : il se dit, avec ce qu'il empêche.
    """
    from ..infra.noms_hotes import FICHIER_HOSTS, ecrire_noms

    resultat = ecrire_noms(inv, repo_meta)
    if resultat.erreur is not None:
        warn(_("hosts_file_failed", path=FICHIER_HOSTS, error=resultat.erreur))
    elif resultat.modifie:
        info(_("hosts_file_written", path=FICHIER_HOSTS))
    for nom in resultat.conflits:
        warn(_("hosts_file_conflict", name=nom, path=FICHIER_HOSTS))


def _hotes_a_attendre(result: ProvisionResult, host: list[str] | None) -> list[str]:
    """Les hôtes dont on attend une réponse, et eux seuls.

    L'output `hosts` du template dérive de `var.hosts`, donc de TOUS les hôtes
    déclarés au meta.yml, et non de ceux que cet apply a créés. Avec `--host`,
    attendre cette liste revient à réclamer une réponse à des machines qu'on a
    explicitement demandé de ne pas monter : `provision` sortait alors en 8 à
    tous les coups dès qu'un dépôt déclare plus d'un hôte, c'est-à-dire presque
    toujours (issue #246). L'output garde son sens, la topologie déclarée avec
    ses adresses, et c'est ici qu'on sait ce qui a été ciblé.
    """
    hotes = sorted(result.hosts)
    if not host:
        return hotes
    cibles = set(host)
    return [fqdn for fqdn in hotes if fqdn in cibles]


def _attendre_les_hotes(
    repo_meta: RepoMetadata, ready_hosts: list[str]
) -> tuple[list[str], bool]:
    """Attend que les machines répondent vraiment : sshd, comptes, cloud-init.

    Rend les avertissements de cloud-init et si l'attente a été dépassée. Ce
    second booléen n'est pas levé en exception tout de suite : le fragment SSH
    et les gestes qui suivent restent utiles. Mais la commande ne doit pas
    conclure au succès, sans quoi elle annonce « N hôtes provisionnés » puis
    sort en 0, et le `run` suivant échoue en « unreachable » sans lien visible
    avec la cause.
    """
    if not ready_hosts:
        return [], False

    from rich.progress import Progress, SpinnerColumn, TextColumn, TimeElapsedColumn

    from ..infra.inventory import HostReadyTimeout, wait_for_hosts_ready

    with Progress(
        SpinnerColumn(),
        TextColumn("[bold]{task.description}"),
        TimeElapsedColumn(),
        transient=True,
        console=console,
    ) as progress:
        task = progress.add_task(_("provision_waiting_ssh"), total=None)

        def _on_attempt(fqdn: str, attempt: int) -> None:
            progress.update(
                task,
                description=_(
                    "provision_waiting_ssh_host", host=fqdn, attempt=attempt
                ),
            )

        try:
            with interruptible(Stage.HOSTS_WAIT):
                # Les hôtes sont joignables, mais leur cloud-init a peut-être
                # mal fini : sans ces avertissements, les labs échoueraient
                # plus tard sur des paquets absents, sans que rien ne relie
                # l'échec au provisionnement.
                return wait_for_hosts_ready(
                    repo_meta, ready_hosts, on_attempt=_on_attempt
                ), False
        except HostReadyTimeout as exc:
            progress.stop()
            warn(_("provision_ssh_timeout", error=str(exc)))
            return [], True
        except Interrupted as exc:
            # L'infrastructure existe déjà : c'est l'attente qui a été coupée,
            # pas la création. Rejouer `provision` est idempotent et reprend
            # exactement ici.
            progress.stop()
            _interrompu(exc, "dsoxlab provision")
            raise  # inatteignable : `_interrompu` sort toujours


def _refuser_ce_qui_echouerait_plus_tard(
    repo_meta: RepoMetadata, provider: str, *, elaguer: bool = False
) -> None:
    """Les causes d'échec connues d'avance, dites avant de perdre du temps.

    Chacune vient d'un échec observé **après** `init` et son téléchargement de
    provider, parfois après l'image de base, sur un message de Terraform ou du
    noyau qui ne nommait ni la cause ni le geste. Les mesurer coûte quelques
    millisecondes ; les découvrir plus loin coûte plusieurs minutes et une
    infrastructure à moitié montée.
    """
    from ..infra import terraform as tf

    # En premier : c'est le seul refus qui protège des machines en marche, et
    # il ne lit qu'un fichier (issue #357).
    refuser_les_hotes_hors_contrat(repo_meta, elaguer=elaguer)

    # Incus et KVM partagent le nom de réseau et le subnet du lab : ils ne
    # peuvent pas coexister. Si un AUTRE provider a encore de l'infra debout,
    # on guide vers `destroy` plutôt que de laisser buter sur « Network is
    # already in use ».
    conflicts = tf.other_active_providers(repo_meta)
    if conflicts:
        error(_(
            "provision_provider_conflict",
            current=provider,
            others=", ".join(conflicts),
            other=conflicts[0],
        ))
        raise typer.Exit(ExitCode.ORPHELINS)

    # Machines fantômes : un provisionnement interrompu après la définition
    # d'un domaine le laisse sur l'hyperviseur sans jamais l'inscrire au state.
    # Terraform ne le voit donc pas, et tout apply suivant meurt sur « domain
    # already exists », une phrase qui ne dit pas quoi faire.
    scan = tf.find_orphan_domains(repo_meta)
    if scan.reason:
        warn(_("orphan_check_skipped", error=scan.reason))
    if scan.orphans:
        error(_("provision_orphan_domains", hosts=", ".join(sorted(scan.orphans))))
        info(_("provision_orphan_fix", cmd=_undefine_command(scan.orphans)))
        raise typer.Exit(ExitCode.ORPHELINS)

    # Nom de pont : le noyau refuse une interface de plus de 15 caractères, et
    # l'échec arrive APRÈS le téléchargement de l'image de base, sur un
    # « Numerical result out of range » qui ne nomme rien (issue #214).
    try:
        verifier_nom_de_pont(repo_meta, provider)
    except NomDePontTropLong as exc:
        error(_(
            "bridge_name_too_long",
            network=exc.reseau, bridge=exc.pont,
            length=len(exc.pont), limit=exc.limite,
        ))
        info(_(
            "bridge_name_fix",
            max_network=exc.max_reseau,
            suggestion=reseau_raccourci(exc.reseau, exc.pont),
        ))
        raise typer.Exit(ExitCode.IMPOSSIBLE) from None

    # Clé SSH du dépôt : sans elle, le keypair cloud serait créé avec une clé
    # publique vide, donc des VM inaccessibles. Vécu sur Outscale.
    ssh_key = repo_meta.path / "ssh" / "id_ed25519"
    if not ssh_key.is_file():
        error(_("provision_no_ssh_key", path=ssh_key))
        raise typer.Exit(1)


def refuser_les_hotes_hors_contrat(
    repo_meta: RepoMetadata, *, elaguer: bool, geste: str = "provision"
) -> None:
    """Refuse un apply qui détruirait des machines que ce ``meta.yml`` ignore.

    Issue #357 : deux checkouts d'un même dépôt partagent le state Terraform,
    nommé par ``repo.id``. Celui qui déclare le moins d'hôtes les détruisait
    en silence au premier ``provision``, VM en cours de lab comprise.

    Le refus vaut **même avec ``--host``** : le ``provision`` suivant sans
    ``--host`` les emporterait. ``--prune`` assume la destruction, en nommant ce
    qui part. Voir docs/decisions/0013-refuse-out-of-contract-hosts.md
    """
    from ..infra import terraform as tf

    etrangers = tf.hotes_hors_contrat(repo_meta)
    if not etrangers:
        return
    noms = ", ".join(etrangers)
    if elaguer:
        warn(_("provision_prune_hotes", hosts=noms))
        return
    logger.warning("state holds hosts absent from meta.yml: %s", noms)
    error(_("hotes_hors_contrat", hosts=noms, repo=repo_meta.id))
    info(_("hotes_hors_contrat_geste", geste=geste))
    raise typer.Exit(ExitCode.HOTES_HORS_CONTRAT)


def _cibles_terraform(
    repo_meta: RepoMetadata, provider: str, host: list[str] | None
) -> list[str]:
    """Les adresses Terraform des `--host` demandés, ou rien pour tout monter."""
    from ..infra.terraform import host_targets

    if not host:
        return []
    targets: list[str] = []
    known = {h.name for h in repo_meta.infra.hosts}
    for fqdn in host:
        if fqdn not in known:
            error(_("host_unknown", fqdn=fqdn, known=", ".join(sorted(known))))
            raise typer.Exit(1)
        try:
            targets.extend(host_targets(provider, fqdn))
        except NotImplementedError as exc:
            error(str(exc))
            raise typer.Exit(2) from None
    info(_("terraform_target", hosts=", ".join(host), count=len(targets)))
    return targets


def _restreindre_aux_hotes(
    inventaire: dict[str, Any], hosts: list[str]
) -> dict[str, Any]:
    """L'inventaire réduit aux hôtes que ce provisionnement vient de rendre prêts.

    Une adresse se déduit de la position de l'hôte dans le ``meta.yml`` : un
    hôte déclaré mais jamais créé a donc une IP dans l'inventaire. Joué sur
    l'inventaire entier, le socle le visait, sortait en UNREACHABLE, et ``start``
    échouait à l'étape 3/4 sur un lab qui n'en avait pas besoin (constaté sur
    ``docker-premier-conteneur`` : le lab ne monte que ``docker.lab``, et le
    socle visait aussi ``docker-client.lab``).
    """
    gardes = set(hosts)
    enfants: dict[str, Any] = {}
    for groupe, contenu in inventaire.get("all", {}).get("children", {}).items():
        membres = {
            nom: variables
            for nom, variables in (contenu.get("hosts") or {}).items()
            if nom in gardes
        }
        enfants[groupe] = {**contenu, "hosts": membres}
    return {"all": {"children": enfants}}


def _poser_le_socle(
    repo_meta: RepoMetadata, hosts: list[str], *, force: bool
) -> None:
    """Joue ``infra.bootstrap`` une fois, et le dit quand il n'y a rien à faire.

    Trois issues possibles, trois messages : le catalogue n'en déclare pas (rien,
    pas même une ligne — c'est le cas courant), le socle est déjà posé et à jour,
    ou il se joue maintenant.

    **Un échec fait échouer `provision`** (code 11). L'infrastructure est debout et
    elle n'est pas utilisable : les labs supposent cette base. Conclure au succès
    ici reviendrait à laisser le premier lab échouer sur une machine nue, sans que
    rien relie l'échec au provisionnement — exactement le défaut que le socle
    devait supprimer.
    """
    from ..infra.ansible import AnsibleNotInstalled, run_playbook
    from ..infra.inventory import build_inventory, read_terraform_outputs
    from ..services.bootstrap import BootstrapAbsent, a_jouer, enregistrer

    try:
        travail = a_jouer(repo_meta, force=force, hosts=hosts)
    except BootstrapAbsent as absent:
        # Même règle que pour une fixture déclarée et absente : le dire avec le
        # chemin attendu, plutôt que de laisser le premier lab buter dessus.
        error(_(absent.cle, path=absent.chemin))
        raise typer.Exit(ExitCode.BOOTSTRAP_ECHOUE) from None

    if travail is None:
        if repo_meta.infra.bootstrap.strip():
            info(_("bootstrap_a_jour"))
        return

    playbook, empreinte = travail
    info(_("bootstrap_starting", playbook=playbook.name, count=len(hosts)))

    try:
        # Un socle vise le CATALOGUE, pas un lab : il n'y a pas de groupe
        # `lab_target` à respecter ici, et les playbooks de socle ciblent `all`
        # ou `labenv`. Mais il ne se joue que sur les hôtes que ce
        # provisionnement a rendus prêts, ceux-là mêmes qu'`enregistrer` retient
        # plus bas : un hôte déclaré et jamais créé a une adresse sans machine.
        inventaire = _restreindre_aux_hotes(
            build_inventory(
                repo_meta, terraform_outputs=read_terraform_outputs(repo_meta)
            ),
            hosts,
        )
        with interruptible(Stage.BOOTSTRAP):
            resultat = run_playbook(playbook, inventaire, quiet=False)
    except Interrupted as exc:
        # Le socle est idempotent par contrat : rejouer `provision` reprend ici,
        # et rien n'est enregistré — donc rien ne fera croire qu'il est posé.
        _interrompu(exc, "dsoxlab provision")
    except AnsibleNotInstalled as exc:
        error(str(exc))
        raise typer.Exit(ExitCode.BOOTSTRAP_ECHOUE) from None
    except Exception as exc:  # noqa: BLE001 — message utilisateur direct
        error(_("bootstrap_echoue", error=str(exc)))
        raise typer.Exit(ExitCode.BOOTSTRAP_ECHOUE) from None

    if resultat.rc != 0:
        error(_("bootstrap_echoue", error=f"rc={resultat.rc} ({resultat.status})"))
        info(_("bootstrap_echoue_suite"))
        raise typer.Exit(ExitCode.BOOTSTRAP_ECHOUE)

    # APRÈS le succès, jamais avant : un marqueur posé sur un échec condamne la
    # machine en silence, et il faudrait deviner qu'il faut l'effacer.
    enregistrer(repo_meta, empreinte, hosts)
    success(_("bootstrap_done", playbook=playbook.name))


@app.command("ssh", help=_("cmd_ssh_help"))
def ssh_cmd(
    host: Annotated[str, typer.Argument(help=_("cmd_ssh_arg"))],
    lab_home: LabHomeOption = None,
) -> None:
    """Ouvre une session SSH interactive sur un host du meta.yml.

    Si l'infrastructure expose un bastion (output Terraform ``bastion``),
    SSH passe automatiquement par ProxyJump (règle non contournable
    pour les providers cloud — REFACTORING-PLAN §11.8).
    """
    from ..infra.inventory import bastion_info, build_inventory, read_terraform_outputs

    root = _root(lab_home)
    repo_meta = _read_repo(root)
    if repo_meta is None:
        error(_("provision_no_meta", root=root))
        raise typer.Exit(1)

    # Accepter le nom court (alma-rhcsa-1) ou le FQDN (alma-rhcsa-1.lab)
    target_fqdn: str | None = None
    for h in repo_meta.infra.hosts:
        if h.name == host or h.name.split(".", 1)[0] == host:
            target_fqdn = h.name
            break
    if target_fqdn is None:
        error(_("ssh_unknown_host", host=host,
                hosts=", ".join(h.name for h in repo_meta.infra.hosts)))
        raise typer.Exit(1)

    tf_outputs = read_terraform_outputs(repo_meta)
    inventory = build_inventory(repo_meta, terraform_outputs=tf_outputs)
    host_vars = inventory["all"]["children"]["labenv"]["hosts"][target_fqdn]
    ip = host_vars["ansible_host"]
    bastion = bastion_info(tf_outputs, repo_meta=repo_meta)

    ssh_key = repo_meta.path / "ssh" / "id_ed25519"
    cmd = [
        "ssh",
        # -F /dev/null : ignore la config SSH perso de l'apprenant.
        "-F", "/dev/null",
        "-o", "StrictHostKeyChecking=no",
        "-o", "UserKnownHostsFile=/dev/null",
        "-o", "LogLevel=ERROR",  # issue #532
        "-i", str(ssh_key),
    ]
    if bastion:
        proxy_target = bastion["fqdn"] or bastion["public_ip"]
        # ProxyCommand explicite avec -i pour le hop bastion
        # (OpenSSH ProxyJump n'applique pas -i aux hops).
        # -F /dev/null aussi côté bastion pour la même raison.
        cmd += [
            "-o",
            (
                f"ProxyCommand=ssh -F /dev/null -W %h:%p "
                f"-i {ssh_key} "
                f"-o StrictHostKeyChecking=no "
                f"-o UserKnownHostsFile=/dev/null -o LogLevel=ERROR "
                f"{bastion['user']}@{proxy_target}"
            ),
        ]
        info(_("ssh_via_bastion", host=target_fqdn, ip=ip,
                bastion=proxy_target))
    else:
        info(_("ssh_connecting", host=target_fqdn, ip=ip))
    cmd.append(f"{host_vars.get('ansible_user', 'ansible')}@{ip}")
    os.execvp("ssh", cmd)  # noqa: S606 — exec direct de ssh sans shell, argv construit en interne


# ── instructor : commandes formateur ─────────────────────────────────────────
