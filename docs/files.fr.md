# Où dsoxlab écrit

**Public :** apprenants, auteurs de catalogue et formateurs. C'est la page de
référence commune aux trois, et le seul endroit où ces emplacements sont écrits.

**Langue :** [English](./files.md) · [Français](./files.fr.md)

dsoxlab conserve son état à deux endroits, et nulle part ailleurs : **dans le
catalogue que vous jouez**, et **sous votre répertoire personnel**. La
progression appartient au premier, elle est donc **par catalogue** : deux
catalogues côte à côte gardent des historiques séparés, et supprimer un
catalogue supprime le sien avec lui.

---

## Dans le dépôt du catalogue

| Chemin | Contenu | Écrit par |
| --- | --- | --- |
| `<catalogue>/.dsoxlab.db` | Base SQLite : `results` (les notes) et `hint_requests` | `check`, `submit`, `hint` |
| `<catalogue>/.dsoxlab-context.json` | Section, niveau, langue, lab, cible et provider actifs, plus la position de lecture du cours | `use`, `run`, `course` |

Les deux sont à ignorer dans le `.gitignore` du catalogue. Aucun des deux ne se
déplace : ils **sont** le dépôt, et c'est ce qui fait suivre la progression au
catalogue plutôt qu'à la machine.

Un catalogue qui déclare des labs `vm` porte aussi une paire de clés SSH, sous
`<catalogue>/ssh/id_ed25519` et son `.pub`, produite par `dsoxlab instructor
bootstrap` sur chaque machine qui le provisionne. Aucune des deux moitiés n'est
commitée : la privée ne doit jamais l'être, et la publique ne sert à rien sans
elle.

---

## Sous votre répertoire personnel

| Chemin | Contenu | Déplacé par |
| --- | --- | --- |
| `~/.local/state/dsoxlab/dsoxlab.log` | Journal complet de chaque commande, quelle que soit la verbosité | `XDG_STATE_HOME` |
| `~/.local/state/dsoxlab/<catalog-id>/terraform/<provider>/` | Répertoire de travail et state Terraform | `XDG_STATE_HOME` |
| `~/.local/state/dsoxlab/<catalog-id>/cloud-init/` | Templates cloud-init recopiés depuis l'outil pour le provisioning | `XDG_STATE_HOME` |
| `~/.local/state/dsoxlab/<catalog-id>/dsoxlab.lock` | Verrou d'écriture de ce catalogue (`flock`) | `XDG_STATE_HOME` |
| `~/.local/state/dsoxlab/<catalog-id>/bootstrap.json` | Empreinte du socle du catalogue (`infra.bootstrap`) après un passage réussi. `provision` rejoue le playbook quand son contenu ne correspond plus, ou sur `--bootstrap` ; `destroy` retire ce fichier | `XDG_STATE_HOME` |
| `~/.local/state/dsoxlab/<catalog-id>/provenance.json` | D'où viennent les ressources provisionnées par ce catalogue : son identifiant, le **chemin absolu du clone au moment du provisionnement**, le provider, l'horodatage UTC, l'identifiant du provisionnement et l'UUID de la ressource. Lu par `dsoxlab infra origin`, mis à jour par `provision`, allégé par `destroy` de ce qu'il a réellement détruit. Schéma versionné (`dsoxlab-provenance-v1`), écriture atomique, un fichier par catalogue parce que le verrou d'écriture l'est aussi. **Aucun secret.** Ce fichier est un cache consultable : la même provenance est posée sur les ressources elles-mêmes (métadonnées libvirt côté KVM, clés de configuration du même nom côté Incus), donc l'effacer ne perd rien et le prochain `provision` le reconstruit | `XDG_STATE_HOME` |
| `~/.cache/dsoxlab/<catalog-id>/inventory.json` | Inventaire Ansible généré | `XDG_CACHE_HOME` |
| `~/.cache/dsoxlab/<catalog-id>/ssh_config` | Configuration OpenSSH générée pour les hôtes du lab | `XDG_CACHE_HOME` |
| `~/.cache/dsoxlab/version-check.json` | Dernière version vue sur PyPI, et sa date | `XDG_CACHE_HOME` |
| `~/.local/share/dsoxlab/demo/` | Catalogue de démonstration installé par `dsoxlab demo` | `XDG_DATA_HOME` |
| `~/.local/share/dsoxlab/catalogs/` | Catalogues installés par `dsoxlab catalog add`, un sous-répertoire par identifiant | `XDG_DATA_HOME` |
| `~/.local/state/dsoxlab/<catalog-id>/labs/` | Points de départ du travail, pour distinguer un lab *prêt* d'un lab *en cours* | `XDG_STATE_HOME` |
| `~/.local/state/dsoxlab/catalogue-actif` | Identifiant du catalogue actif, celui qu'on utilise sans se placer dans son répertoire | `XDG_STATE_HOME` |
| `~/.local/state/dsoxlab/sessions/<portail>-<empreinte>.json` | Session de portail ouverte par `dsoxlab login` : les jetons qui autorisent `push` à écrire sur votre compte. Mode `0600`, un fichier par portail, supprimé par `dsoxlab logout` | `XDG_STATE_HOME` |
| `~/.ssh/config.d/<catalog-id>.conf` | Fragment SSH des hôtes du lab, pour que `ssh`, `scp` et votre IDE les atteignent par leur nom | aucune |
| `/etc/hosts`, bloc `# BEGIN dsoxlab <catalog-id>` | Noms et adresses des hôtes du lab, pour que `curl`, `ping` et votre navigateur les résolvent aussi. Écrit par `provision` (par `sudo` au besoin), retiré par `destroy` | aucune |

`<catalog-id>` est le `repo.id` du `meta.yml` du catalogue. Le verrou retombe
sur le nom du répertoire suffixé d'une empreinte de son chemin absolu quand
aucun `meta.yml` n'est lisible : deux clones du même catalogue partagent ainsi
un seul verrou et un seul state Terraform.

Le state Terraform est délibérément **hors** du catalogue : un state posé dans
un dépôt de labs finit commité, et un state commité ment.

Deux de ces fichiers sont des caches, et les perdre ne coûte qu'une
régénération : `inventory.json` et `ssh_config` sont reconstruits à la prochaine
commande qui en a besoin. Tout ce qui pointerait sur le `ssh_config` généré (un
`Include`, un profil d'IDE) doit donc tolérer sa disparition.

`dsoxlab completion install` écrit en dehors de ces deux familles, une fois :
la complétion (`~/.zfunc/_dsoxlab` plus une ligne dans `~/.zshrc`, ou
`~/.bash_completion.d/dsoxlab` plus une ligne dans `~/.bashrc`).

Jusqu'en 0.1.61, `dsoxlab install` écrivait aussi un wrapper dans
`~/.local/bin/dsoxlab`. Ce n'est plus le cas : `uv tool install` et `pipx` y
posent leur lanceur, et écrire par-dessus un lien symbolique écrit dans sa
cible. S'il en reste un d'une ancienne installation, il vous appartient de le
retirer.

---

## Préférences utilisateur

Les préférences utilisateur sont enregistrées dans
  `~/.config/dsoxlab/config.toml` (ou sous `XDG_CONFIG_HOME`).
  `dsoxlab config show` affiche les valeurs effectives et leur provenance.
  L'ancien fichier YAML n'est pas lu. Contexte du catalogue, état fournisseur
  et jetons d'authentification restent séparés.

## Ce qui n'existe pas

Ces chemins ont été documentés par le passé. Ils figurent ici pour que personne
ne les cherche à nouveau :

- **Aucun `~/.config/dsoxlab/config.yaml`.** Les préférences utilisent TOML.
- **Aucun `~/.local/share/dsoxlab/progress.db`.** Les notes vivent dans
  `<catalogue>/.dsoxlab.db`, catalogue par catalogue.

---

## Variables d'environnement

| Variable | Effet |
| --- | --- |
| `LAB_HOME` | Racine du catalogue à jouer, au lieu de la détection automatique |
| `DSOXLAB_LANG` | Langue d'affichage (`en` / `fr`), prioritaire sur le fichier de contexte |
| `DSOXLAB_PROVIDER` | Provider d'infrastructure, prioritaire sur `dsoxlab use --provider` |
| `DSOXLAB_TARGET` | Cible par défaut d'un lab `vm`, quand la session n'en fixe aucune |
| `DSOXLAB_PAGER` | Pagineur de `course` et `challenge` (puis `PAGER`, défaut `less -RFX`) |
| `DSOXLAB_LOG` | Surcharge le niveau console sauf verbosité CLI explicite |
| `DSOXLAB_ANSIBLE_VERBOSITY` | Verbosité Ansible (0–3), indépendante du debug DSOXLab |
| `DSOXLAB_HOST_READY_TIMEOUT` | Secondes d'attente d'un hôte fraîchement provisionné (défaut 180) |
| `DSOXLAB_NO_UPDATE_CHECK` | À `1`, coupe l'avis quotidien de nouvelle version |
| `DSOXLAB_PORTAL_LOCAL` | À `1`, accepte une `learning.portal_url` en `http` **vers localhost seulement**, pour qui écrit un portail. Désactivé par défaut, et jamais une décision du catalogue |
| `DSOXLAB_OUTSCALE_PROFILE`, `DSOXLAB_AWS_PROFILE` | Profil d'identifiants de ces providers |

Trois autres sont **posées par dsoxlab** et ne se règlent pas à la main :
`DSOXLAB_TARGET_HOST` (l'hôte que les tests doivent inspecter, ce qui permet à un
lab multi-distributions de valider la cible choisie) et `LAB_NO_REPLAY=1`, toutes
deux exportées vers pytest ; et `DSOXLAB_LAB_SESSION` (l'identifiant du lab) dans
la session ouverte par `run`, ce qui permet à `submit` de savoir qu'il y tourne.

---

## Cette page ne peut plus dériver

`tests/test_documentation_synchrone.py` dérive les emplacements réels **en
appelant le code**, les mêmes fonctions que la CLI appelle, et échoue dès qu'un
chemin cité dans une page de documentation ne correspond à aucun d'eux. Les faux
`progress.db` et `config.yaml` ci-dessus sont ce qui l'a motivé : ils sont
restés documentés des mois durant, faute de quelqu'un pour lire la documentation
et le code en même temps.
