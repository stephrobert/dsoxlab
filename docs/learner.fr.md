# dsoxlab pour l'apprenant

**Public :** vous voulez jouer des labs. Vous n'écrivez pas de catalogue et vous
ne montez pas une plateforme de formation : ces deux métiers ont [leurs propres
pages](./README.fr.md).

**Langue :** [English](./learner.md) · [Français](./learner.fr.md)

---

## Installer

Deux prérequis, et pas un de plus : **Python 3.11 ou plus récent**, et
[`uv`](https://docs.astral.sh/uv/getting-started/installation/) ou `pipx` pour
installer dsoxlab. Si vous n'avez ni l'un ni l'autre, `uv` s'installe en une
ligne et ne demande aucun droit d'administration.

```bash
uv tool install dsoxlab      # ou : pipx install dsoxlab
dsoxlab --version
```

Rien à cloner, rien à compiler. En option, `dsoxlab install` ajoute la
complétion pour bash et zsh (rechargez votre shell ensuite).

---

## Votre premier lab, en cinq minutes

Nul besoin de catalogue pour commencer. `dsoxlab demo` installe un catalogue de
démonstration d'un seul lab, dont le sujet est dsoxlab lui-même : la boucle que
vous répéterez sur tous les autres.

```bash
dsoxlab demo                    # l'installe et dit quoi faire ensuite
cd ~/.local/share/dsoxlab/demo

dsoxlab course premiers-pas     # la leçon
dsoxlab run premiers-pas        # vous dépose dans le répertoire de travail
dsoxlab challenge premiers-pas  # la mission
dsoxlab check premiers-pas      # les tests, et la note
```

Ni VM, ni conteneur, ni Docker : il tourne partout où dsoxlab tourne.

---

## Ensuite, un vrai catalogue

Les labs vivent dans leurs propres dépôts, publiés séparément du moteur.
Installez-en un par son nom — l'outil connaît `linux`, `ansible` et
`terraform` — ou par n'importe quelle URL git. `catalog add` le clone sous
`~/.local/share/dsoxlab/catalogs/` et le rend **actif**, c'est-à-dire celui que
dsoxlab sert quand vous n'êtes pas dans un répertoire de catalogue. Un simple
`git clone` fonctionne aussi, et alors le catalogue où vous êtes est celui
qu'il sert.

```bash
dsoxlab catalog add linux       # ou une URL git, ou : git clone … && cd …
dsoxlab doctor                  # ce que ce catalogue exige, et ce qui manque
dsoxlab list-labs
dsoxlab show <lab-id>
dsoxlab start <lab-id>          # contexte, prérequis, infrastructure, session
```

`start` est la commande à apprendre en premier. Un lab demande des étapes dans
un ordre que rien ne vous dit — poser le contexte, vérifier les prérequis,
monter les machines quand le lab en veut, préparer puis ouvrir la session — et
`start` les joue **en annonçant chacune avec la seule commande qui la rejoue
seule**. Quand une étape échoue, le message la nomme avec sa commande, et rien
au-delà n'est tenté : vous ne cherchez jamais laquelle de `use`, `doctor`,
`provision` ou `run` vous avez sautée.

`dsoxlab doctor` ne rapporte que ce dont *ce* catalogue a besoin : un catalogue
fait de labs shell ne réclame jamais d'hyperviseur. `dsoxlab doctor --fix`
répare ce qui peut l'être sans risque.

### Ce qu'un lab `vm` demande à votre machine

Deux sortes de labs, et seule la première est gratuite. Un lab **`shell`** se
joue dans un répertoire de votre machine : le lab de démonstration en est un,
et tout le catalogue Terraform aussi. Un lab **`vm`** démarre de vraies
machines virtuelles à côté de vous, et votre machine doit donc pouvoir les
faire tourner. Il lui faut **Linux avec KVM** : les hyperviseurs packagés sont
KVM/libvirt et Incus. Sous Windows, les labs `vm` passent par WSL2 ou par
[l'appliance](./appliance.fr.md). Dans une machine virtuelle, ils
réclament en plus la virtualisation imbriquée, qui s'active sur l'hôte et non
dans l'invité.

**Sous Windows 11, dsoxlab fonctionne dans WSL2**, labs `vm` compris.
Installez une distribution Linux dans WSL2, puis dsoxlab dedans, comme sur
n'importe quelle machine Linux. Aucun réglage n'est nécessaire : Windows 11
active par défaut la virtualisation imbriquée pour WSL2, donc `/dev/kvm` est
présent, et les images WSL récentes démarrent systemd, dont libvirt a besoin.
Testé sur Windows 11 25H2 (build 26200), WSL 2.7.14 (noyau 6.18), Ubuntu
24.04.5 et dsoxlab 0.9.8 : labs `shell` et `vm` joués, avec le provider `kvm`.
Docker et Incus n'y ont pas été testés. Sous Windows 10, ou si vous préférez
éviter WSL2, prenez [l'appliance](./appliance.fr.md).

Le chemin court : lancez `dsoxlab doctor`. Il liste d'un coup toutes les
étapes qui manquent, numérotées dans l'ordre où les faire, chaque commande
seule sur sa ligne, pour votre distribution (lue dans `/etc/os-release`).
Ensuite, `dsoxlab doctor --fix` affiche le plan et le lance une fois que vous
l'avez confirmé : les étapes sans sudo par dsoxlab lui-même, celles avec sudo
par **le playbook du poste livré avec dsoxlab** (`templates/ansible/poste.yml`),
joué une seule fois. Il est écrit avec les modules d'Ansible, rafraîchit
l'index APT avant toute installation et laisse tel quel ce qui est déjà en
place : le relancer ne fait pas de mal. dsoxlab vous demande votre mot de passe
sudo une fois, seulement si sudo en exige un, et affiche un avancement court :
seulement ce qui change sur votre machine, et ce qui échoue avec le message
d'Ansible. Chaque étape est revérifiée juste après, et le premier échec arrête
tout.

`--fix` installe le socle KVM. Deux options l'élargissent : `--fix --clients`
ajoute Docker, Incus et Zellij, et `--fix --all` installe tous les composants pris en
charge (KVM, Docker, Incus, Zellij, Terraform, Ansible et ses collections).
`--fix --zellij` installe Zellij seul, sans sudo, pour `dsoxlab tui`.

Les mêmes étapes à la main. Sur **Debian ou Ubuntu** :

```bash
sudo apt install git
sudo apt install libvirt-clients libvirt-daemon-system qemu-system-x86
sudo usermod -aG kvm,libvirt $USER
sudo virsh pool-define-as default dir --target /var/lib/libvirt/images
sudo virsh pool-build default
sudo virsh pool-start default
sudo virsh pool-autostart default
sudo apt update && sudo apt install ca-certificates curl gpg
curl -fsSL https://apt.releases.hashicorp.com/gpg | sudo gpg --dearmor --yes -o /usr/share/keyrings/hashicorp-archive-keyring.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/hashicorp-archive-keyring.gpg] https://apt.releases.hashicorp.com $(. /etc/os-release && echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}") main" | sudo tee /etc/apt/sources.list.d/hashicorp.list
sudo apt update && sudo apt install terraform
```

Sur **AlmaLinux, Rocky ou RHEL** (libvirt n'y démarre pas tout seul) :

```bash
sudo dnf install git
sudo dnf install libvirt qemu-kvm
sudo systemctl enable --now libvirtd
sudo usermod -aG kvm,libvirt $USER
sudo virsh pool-define-as default dir --target /var/lib/libvirt/images
sudo virsh pool-build default
sudo virsh pool-start default
sudo virsh pool-autostart default
sudo dnf install -y yum-utils
sudo yum-config-manager --add-repo https://rpm.releases.hashicorp.com/RHEL/hashicorp.repo
sudo dnf -y install terraform
```

Fermez ensuite votre session et rouvrez-la : les groupes `kvm` et `libvirt` ne
valent que pour une nouvelle session. Puis, sur toutes les distributions,
depuis le catalogue :

```bash
uv tool install ansible-core
dsoxlab use --provider kvm
ansible-galaxy collection install -r requirements.yml --no-deps
dsoxlab instructor bootstrap
mkdir -p ~/.ssh && t=$(mktemp) && { echo 'Include ~/.ssh/config.d/*.conf'; cat ~/.ssh/config 2>/dev/null || true; } > "$t" && mv "$t" ~/.ssh/config && chmod 600 ~/.ssh/config
```

Ces commandes installent Ansible (par `uv`, sans sudo), choisissent le
provider, installent les collections Ansible qu'appellent les playbooks du
catalogue, créent la clé SSH du catalogue (le mot « instructor » nomme la
commande, lancez-la quand même : un catalogue que vous clonez ne porte aucune
clé, et `provision` refuse de démarrer sans elle), et font lire à `ssh` les
fichiers que dsoxlab écrit dans `~/.ssh/config.d/`. La dernière marche sur un
`~/.ssh/config` vide ou absent, ce que ne fait pas un `sed -i '1i …'`.

Si `doctor` signale le firmware EFI absent : `sudo apt install ovmf` sur Debian ou
Ubuntu, `sudo dnf install edk2-ovmf` sur la famille RHEL. Il arrive d'habitude avec QEMU.

Une mémoire trop petite pour tout le catalogue ne bloque rien : `doctor` le dit
sous « À savoir », et `dsoxlab provision --host <machine>` ne monte que la
machine du lab que vous jouez.

Docker ne sert qu'aux catalogues dont les labs déclarent des conteneurs ;
`dsoxlab doctor --fix --clients` l'installe, depuis le dépôt de Docker. À la
main, sur Debian ou Ubuntu (remplacez `ubuntu` par `debian` dans les deux URL
sur Debian) :

```bash
sudo apt update
sudo apt install ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
sudo tee /etc/apt/sources.list.d/docker.sources <<EOF
Types: deb
URIs: https://download.docker.com/linux/ubuntu
Suites: $(. /etc/os-release && echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}")
Components: stable
Architectures: $(dpkg --print-architecture)
Signed-By: /etc/apt/keyrings/docker.asc
EOF
sudo apt update
sudo apt install docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo usermod -aG docker $USER
```

Sur la famille RHEL :

```bash
sudo dnf -y install dnf-plugins-core
sudo dnf config-manager --add-repo https://download.docker.com/linux/rhel/docker-ce.repo
sudo dnf install docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo systemctl enable --now docker
sudo usermod -aG docker $USER
```

Zellij ne sert qu'à `dsoxlab tui`, `run --immersive` et `start --immersive` ;
chaque lab se joue aussi sans lui. `dsoxlab doctor --fix --zellij` l'installe seul
dans `~/.local/bin` (ce dossier doit être dans votre `PATH`). Aucun dépôt de
base de Debian ou d'Ubuntu ne le propose (rien sur Ubuntu 24.04). `doctor`
télécharge la release éprouvée avec dsoxlab (0.46.1) et contrôle sa somme SHA256 avant de
l'installer. À la main :

```bash
cd $(mktemp -d) && A=zellij-$(uname -m)-unknown-linux-musl && curl -fsSLO https://github.com/zellij-org/zellij/releases/download/v0.46.1/$A.tar.gz && curl -fsSLO https://github.com/zellij-org/zellij/releases/download/v0.46.1/$A.sha256sum && tar xzf $A.tar.gz && echo "$(cut -d' ' -f1 $A.sha256sum)  zellij" | sha256sum -c - && install -D -m 0755 zellij ~/.local/bin/zellij
```

Incus est packagé sur Debian et Ubuntu (`sudo apt install incus genisoimage qemu-system-x86 ovmf`, puis `sudo usermod -aG incus-admin $USER` et `sudo incus admin init --auto`, et une reconnexion), et dans
aucun dépôt de base de la famille RHEL.

---

## La boucle

| Étape | Commande | Effet |
| --- | --- | --- |
| 1 | `dsoxlab list-labs` | Parcourir le catalogue. `--section`, `--level`, `--type`, `--bloc` le réduisent |
| 2 | `dsoxlab use <section>/<niveau>` | Fixer un contexte actif, pour que les commandes suivantes cessent de demander |
| 3 | `dsoxlab show <id>` | Compétences, runtime, durée estimée, statut |
| 4 | `dsoxlab course <id>` | Toute la leçon ; `--next` la sert section par section |
| 5 | `dsoxlab run <id>` | Préparer l'environnement et y ouvrir une session |
| 6 | `dsoxlab challenge <id>` | La mission à accomplir |
| 7 | `dsoxlab hint <id>` | L'indice suivant, au prix de quelques points |
| 8 | `dsoxlab check <id>` | Jouer les tests, calculer la note, l'enregistrer |
| 9 | `dsoxlab submit <id>` | Pareil, puis clore la session pour de bon |
| 10 | `dsoxlab reset <id>` / `clean <id>` | Repartir de zéro, ou démonter l'environnement |

Dès qu'un lab est actif dans la session, l'identifiant devient optionnel :
`dsoxlab check` sait dans quel lab vous êtes.

`dsoxlab next` recommande la suite dans le contexte actif, `dsoxlab progress`
montre où vous en êtes bloc par bloc, et `dsoxlab scores` liste votre
historique.

### Ce que `run` ouvre vraiment

Un lab `shell` vous rend un sous-shell dans le répertoire de travail du lab, sur
votre propre machine. Un lab `vm` provisionne ou réutilise les machines déclarées
par le catalogue et ouvre une session SSH sur la cible. Dans les deux cas on en
sort par `exit`, et `dsoxlab check` fonctionne depuis cette session comme depuis
l'extérieur.

---

## Lire le cours

Deux commandes, deux choses différentes :

- **`dsoxlab course`** affiche la leçon livrée avec le lab, dans le terminal.
- **`dsoxlab guide`** affiche l'adresse du guide en ligne du lab, qui
  s'affiche exactement comme publié une fois ouvert, avec ses images et sa
  navigation. `--open` l'ouvre dans votre navigateur : dsoxlab ne navigue jamais
  de lui-même, l'adresse venant du catalogue. `--print` reste pour les scripts et
  vaut le défaut.

`course` et `challenge` passent par un pagineur dès que leur sortie dépasse la
hauteur du terminal : un cours de plusieurs centaines de lignes reste lisible
sans dépendre du scrollback. Les tubes et les redirections ne sont jamais
paginés, ils reçoivent le texte entier.

```bash
DSOXLAB_PAGER='bat --plain' dsoxlab course   # choisir son pagineur (défaut : less -RFX)
dsoxlab course --no-pager                    # tout afficher d'un coup
dsoxlab course > cours.txt                   # jamais paginé : texte brut
```

---

## Votre note

La note part de **100**, ou du barème que déclare le `challenge/hints.yaml` du
lab, et chaque indice pris coûte des points. `check` calcule la note finale et
l'enregistre, `scores` affiche l'historique.

Un lab qui déclare `exam_passing_score` est un examen : `submit` en rend un
**verdict réussi ou échoué** face à ce seuil, exprimé en pourcentage du barème
propre au lab.

Les tests lisent l'**état du système**, pas les commandes que vous avez tapées.
Aucun crédit pour avoir tapé la bonne commande, aucune pénalité pour être arrivé
au même état autrement.

### Ce que `check` vous montre, et pourquoi cela dépend du lab

Un lab enseigne, une épreuve évalue. Les deux ne peuvent donc pas vous en dire
autant, et ce n'est pas un réglage de verbosité : c'est le **type du lab** qui
décide, et l'auteur peut le forcer par `feedback:` dans le `lab.yaml`.

| Ce que vous jouez | Ce que `check` affiche d'un critère raté |
| --- | --- |
| un lab (`feedback: full`) | le libellé, **et le message entier** que l'auteur a écrit, avec son geste de réparation |
| un défi (`first-line`) | le libellé et la **première ligne** du message, pas plus : un défi n'a pas à rendre la solution avec l'énoncé de l'échec |
| une épreuve (`verdict`) | le libellé et le verdict, **aucun message** |

Sur une épreuve, **`-v` et `--json` ne donnent rien de plus**, et ils le disent
plutôt que de se taire. Le détail n'existe pas pour une épreuve, il n'est pas
caché derrière une option. Toute épreuve est concernée : un lab `capstone`, et
tout lab qui déclare un `exam_passing_score`.

### « Non évalué » n'est pas « raté »

Un critère peut sortir **non évalué** : la machine n'a pas pu le vérifier, parce
qu'une fixture a échoué ou que les tests n'ont pas pu être collectés. Il
s'affiche alors avec un `?` et sa mention, jamais avec la croix rouge d'un
échec :

```text
Ce qu'il reste à faire, d'après les tests :
  ✘ le fichier de réponses existe
      reponses/cours.txt manquant. Le mot se lit dans : dsoxlab course …
  ? la persistance après redémarrage (non évalué : vérification impossible)
```

Les deux lignes appellent des gestes opposés : la première, corriger votre
travail ; la seconde, relancer `dsoxlab check`, et regarder votre poste si elle
revient. Cette distinction vaut pour les trois politiques d'affichage.

Le cas extrême existe aussi : quand **rien** n'a pu être mesuré, aucune note
n'est calculée et **rien n'est enregistré**. Une absence de mesure n'est pas un
zéro, et `check` comme `submit` sortent alors en code `1` : il n'y a rien à
conclure d'une mesure qui n'a pas eu lieu.

### `-v` se place avant la commande

C'est une option **globale**, lue avant que la sous-commande existe :

```bash
dsoxlab -v check mon-lab      # fonctionne
dsoxlab check mon-lab -v      # « No such option: -v », code 2
```

---

---

## Remettre votre résultat

Un catalogue peut déclarer un **portail de formation**. Quand c'est le cas,
`submit` se termine par un lien qui porte votre résultat :

```text
Portail déclaré par ce catalogue :
  formation.example.org

Rien n'a été envoyé par dsoxlab. Ouvrez ou copiez ce lien pour ajouter le résultat :
https://formation.example.org/mon-apprentissage/#dsoxlab=eyJzY2hlbWEiOiJkc294…
```

Rien n'est envoyé et rien n'est ouvert : vous ouvrez le lien là où se trouve
votre navigateur, qui n'est pas forcément la machine qui joue le lab. Le lien
s'affiche aussi après une tentative ratée, parce qu'une preuve atteste ce qui
s'est passé.

Sans portail, ou quand un lien n'est pas pratique, la même preuve existe en
fichier. Elle porte vos notes et rien de votre machine — ni chemin, ni nom
d'hôte, ni nom :

```bash
dsoxlab export --lab <id> -o preuve.json     # la dernière tentative d'un lab
dsoxlab export -o historique.json            # tout ce que ce catalogue a enregistré
```

Ce que contient le document, champ par champ, est sur [la sortie
machine](./machine-output.fr.md#export).

### Ou un compte, quand le catalogue en déclare un

Un catalogue peut aller plus loin et déclarer un **compte où se synchroniser**.
Trois commandes existent alors, et ce sont les seules qui lui parlent :

```bash
dsoxlab login     # se connecter, une fois
dsoxlab push      # envoyer vos tentatives enregistrées
dsoxlab logout    # oublier la session sur cette machine
```

Rien ne part avant que vous tapiez `push`. `check` et `submit` enregistrent en
local et n'envoient rien, comme avant. La première fois qu'un `check` ou un
`submit` enregistre une tentative sur votre machine, dans un terminal, dsoxlab
vous rappelle ces commandes, une seule fois, avec `dsoxlab push --dry-run` pour
voir d'abord ce qui serait envoyé. Il ne le répète pas, et n'envoie rien.

`push` fusionne : il lit ce que le compte porte déjà, ajoute ce qui lui manque,
et **n'écrit rien du tout** quand le compte est déjà exactement à jour. Il le
dit, plutôt que de brûler une révision. Il rapporte aussi ce qu'il n'a pas
envoyé, et pourquoi.

`login` ouvre la page de connexion du portail dans votre navigateur, par un
flux OAuth standard avec PKCE. En SSH, ou dès qu'aucun navigateur n'est
joignable, `--no-browser` affiche l'URL à ouvrir ailleurs et vous demande de
recopier l'adresse sur laquelle vous atterrissez. C'est le portail qui décide de
la forme de ce retour : le message dit donc laquelle attendre.

La session vit dans `~/.local/state/dsoxlab/sessions/`, un fichier par portail,
lisible de vous seul (mode `0600`). Elle est liée au portail qui l'a émise : un
autre catalogue, même déclarant le même émetteur, ne peut pas s'en servir.
`logout` supprime le fichier ; il ne révoque rien côté portail, ce qui se fait
depuis votre compte.

## Langue

Chaque message existe en anglais et en français.

```bash
DSOXLAB_LANG=fr dsoxlab list-labs     # le temps d'un appel
dsoxlab use linux --lang fr           # durablement, pour ce catalogue
```

Priorité : `DSOXLAB_LANG` > le fichier de contexte du catalogue > le `LANG` du
système > `en`.

---

## Où vit votre progression

Dans le catalogue lui-même : `<catalogue>/.dsoxlab.db` pour les notes et les
indices, `<catalogue>/.dsoxlab-context.json` pour le contexte actif. La
progression est donc **par catalogue**, et copier le répertoire du catalogue
copie votre historique avec lui. La liste complète des emplacements est sur
[Où dsoxlab écrit](./files.fr.md).

---

## Quand quelque chose se passe mal

- **`dsoxlab doctor`** dit ce que ce catalogue exige et ce qui manque, en deux
  tableaux : ce qui vous bloque ici, et ce qui n'est qu'informatif.
- **`dsoxlab support`** produit un rapport de diagnostic anonymisé, prêt à
  coller dans une issue (aucun chemin personnel, aucune adresse publique).
  `--json` rend le même contenu sous forme de document machine.
- **Le journal est toujours écrit**, quelle que soit la verbosité, dans
  `~/.local/state/dsoxlab/dsoxlab.log`. Inutile de rejouer une commande pour
  savoir ce qu'elle a fait : `-v`, `-vv` et `--debug` ne changent que ce qui
  arrive à votre terminal.

Quatre codes de sortie méritent d'être reconnus :

| Code | Sens |
| --- | --- |
| `1` | La commande s'est exécutée, et la réponse est non : un test qui échoue, un identifiant de lab inconnu. Cela concerne votre travail, pas votre installation |
| `2` | La commande n'a pas pu s'exécuter : pas encore d'infrastructure, une fixture absente du lab. Quelque chose est à préparer, et le message dit quoi |
| `7` | Une autre commande dsoxlab écrit déjà dans ce catalogue. Le message la nomme : l'attendre, ou fermer l'autre terminal |
| `130` | Vous avez interrompu la commande (Ctrl-C). Le message indique comment reprendre |

[La liste complète](./exit-codes.fr.md) intéresse un script, pas vous.

**Une mise à jour qui a supprimé la commande `dsoxlab`.** Avant la 0.13.10,
`doctor --fix` pouvait laisser des fichiers appartenant à root dans
l'installation de dsoxlab. Le `uv tool upgrade dsoxlab` ou le
`uv tool install --reinstall` suivant s'arrête alors sur `Permission denied` et
ne laisse plus de commande `dsoxlab`. Rendez les fichiers à votre compte, puis
réinstallez :

```bash
sudo chown -R "$USER": "$(uv tool dir)/dsoxlab"
uv tool install --reinstall dsoxlab
```

---

## Rester à jour

dsoxlab regarde une fois par jour si une version plus récente existe sur PyPI et
le dit en fin de commande, sur la sortie d'erreur. Hors ligne, il se tait.

```bash
uv tool upgrade dsoxlab            # ou : pipx upgrade dsoxlab
DSOXLAB_NO_UPDATE_CHECK=1 …        # couper l'avis
```

---

## Pour aller plus loin

- [Toutes les commandes, produites par la CLI elle-même](./commands.fr.md)
- [Où dsoxlab écrit](./files.fr.md)
- [Écrire son propre catalogue](./catalog-author.fr.md)
- [Monter les machines qu'un lab `vm` demande](./trainer.fr.md)
- [L'appliance](./appliance.fr.md), si installer l'outil n'est pas une option

## Mode immersif et espace de formation (bêta)

`dsoxlab tui` et `--immersive` sont en bêta : ils sont testés et maintenus,
et leurs touches comme leurs écrans peuvent encore changer d'une version à
l'autre. Chaque lab se joue aussi sans eux, en ligne de commande.

Installez [Zellij](https://zellij.dev/) sur le poste qui exécute dsoxlab, pas dans la VM : `dsoxlab doctor --fix --zellij` installe la version éprouvée avec dsoxlab, la 0.46.1, sans sudo (Linux seulement). dsoxlab refuse un Zellij antérieur à la 0.45.1. Avec la 0.45.1, les panneaux qu'ouvre l'espace de formation (traces Ansible, contrôle d'installation, rapport de diagnostic, connexion, ajout de catalogue) ne s'affichent jamais : relancez `dsoxlab doctor --fix --zellij` pour passer à la 0.46.1. Dans un terminal interactif, hors d'une session Zellij existante :

```bash
dsoxlab start --immersive       # prochain lab suggéré, prérequis et VM
dsoxlab start <id> --immersive  # lab choisi, prérequis et VM
dsoxlab run <id> --immersive    # VM déjà prête
# Pour choisir une autre cible :
dsoxlab run <id> --target <cible> --immersive
```

La colonne de gauche présente trois panneaux : Mission, Cours et Validation.
Cliquez sur leur titre pour les afficher. La colonne de droite conserve le terminal de travail, même quand vous changez de panneau à gauche. F6 change le focus,
F10 ferme l'espace de travail. Les raccourcis Ctrl usuels de Vim restent
transmis au terminal ; F6 et F10 sont réservées. Les résultats ne sont pas
envoyés au portail automatiquement.

**Touches de l'espace.** F6 passe le focus de la colonne du cours au terminal,
F7 et F8 se déplacent vers le haut et le bas dans une colonne, **F9 ouvre un second
terminal** (flottant, même répertoire et même connexion SSH que le premier ;
`exit` le ferme ; seulement dans un lab lancé seul avec `--immersive` : dans
l'espace de formation, où plusieurs labs partagent une session, F9 n'est pas liée
et la barre du bas ne la propose pas, ouvrez un terminal depuis l'onglet du lab).
Dans le panneau du cours : les flèches ou
`j` `k` avancent d'une ligne, Page Up/Down, Espace et `b` d'un écran (moins deux
lignes), la molette de trois lignes par cran, Début et Fin vont aux extrémités.

**Scinder le terminal.** Le bouton « s Scinder le terminal », dans la barre
au-dessus du terminal d'un lab, ouvre un « Terminal 2 » sous le premier, avec la
même session : le même dossier pour un lab shell, la même connexion SSH pour un
lab VM. On édite un fichier en haut et on tape ses commandes en bas. `exit`
ferme le terminal du bas. Ce bouton marche aussi dans l'espace de formation, où
F9 n'est pas liée.

**Aide.** Le bouton « ? Aide », en haut à droite de chaque écran, ouvre l'aide
complète : ce qu'est DSOXLab, le déroulé d'un lab, le démarrage, le
copier-coller, le terminal scindé, les touches et un tableau « quand ça coince ».
Dans l'espace de formation, la touche `?` l'ouvre aussi. Échap ou `q` la ferme.
La version de dsoxlab s'affiche juste à gauche du bouton.

**Sortir.** Les trois mêmes touches font la même chose sur tous les écrans :

| Touche | Où | Effet |
| --- | --- | --- |
| `q` | espace de formation | quitter DSOXLab |
| Alt+q | dans un lab | revenir à l'espace de formation ; le lab reste ouvert dans son onglet |
| Alt+w | dans un lab ouvert depuis l'espace de formation | fermer l'onglet de ce lab |
| F10 | partout | quitter DSOXLab ; dans l'espace de formation, une confirmation nomme le programme qui tourne encore dans un terminal de lab |
| Esc | partout | revenir d'un cran, fermer une fenêtre, annuler |

Un lab lancé avec `--immersive` depuis la ligne de commande n'a pas d'espace de
formation où revenir : Alt+q y quitte, comme F10. La barre du bas de l'écran indique
toujours ce que fait Alt+q dans la session en cours.

**Vues et actions d'un lab.** `1`, `2` et `3` (ou Tab) passent du Cours au
Challenge et aux Résultats. Les autres touches sont des actions, dessinées comme
des touches de clavier : `4` valide le lab (lance la vérification et le note),
`g` ouvre le guide en ligne, `h` demande un indice, `?` ouvre l'aide. Quand une
page n'a pas pu être chargée, elle le dit et `R` relance la commande.

**Indices.** Tapez `h` dans le panneau du cours. Une fenêtre annonce le coût du
prochain indice et ce que vous avez déjà dépensé ; rien n'est encore facturé.
Tapez `o` (ou `y`) pour voir l'indice et le payer, toute autre touche pour annuler.
Un indice fermé ne se relit pas dans le panneau : le moteur ne donne que le suivant.

**Souris et presse-papier.** Zellij capte la souris : le clic droit de votre
console ne colle donc plus le presse-papier. Maintenez Maj en cliquant, ou
utilisez Ctrl+Maj+V, pour coller comme d'habitude. Le panneau survolé par la
souris prend le focus : le texte arrive donc dans le terminal que vous pointez,
et non dans le cours. Dans le cours, un clic sur une commande la copie, et un
glisser sur les lignes d'un bloc de code les copie. Pour rendre la souris à la
console, lancez avec `DSOXLAB_IMMERSIVE_MOUSE=0` : les boutons du panneau ne
répondent alors qu'au clavier (`n p v s / f`).

**WSL.** Utilisez le Terminal Windows plutôt que la console standard de Windows
(`cmd`) : la console standard affiche les emoji en carrés et peut écrire du texte
brut là où elle ne comprend pas une séquence de terminal. dsoxlab vous prévient
quand il voit WSL sans le Terminal Windows. Le panneau du cours retire les emoji
de la prose (les blocs de code restent tels quels). Si un terminal se fige :
Ctrl+Q après un Ctrl+S involontaire ; sinon, depuis une seconde fenêtre WSL,
`zellij list-sessions` puis `zellij kill-session <nom>`, et `dsoxlab resume`.

La validation ne démarre qu'après sélection de son panneau et pression sur
Entrée. Entrée permet également de relancer une commande terminée. Dans les
panneaux de lecture, utilisez les commandes habituelles du pager (flèches,
Page Up/Down, q). Le moteur de validation et le catalogue restent sur le poste.
Aucun fichier pédagogique, test ou identifiant n'est ajouté dans la VM.

Ce prototype couvre les labs shell (dans leur répertoire de travail), les labs VM avec session locale (à la racine du catalogue) et les sessions SSH KVM/Incus. Pour les labs multimachines, les terminaux supplémentaires correspondent uniquement aux hôtes de la cible et de ses rôles. Cliquez sur leur titre pour les sélectionner. Il n'installe pas Zellij et ne modifie pas sa configuration
personnelle. Pour revenir au comportement habituel, omettez --immersive.

### Recette manuelle

1. Jouer un lab VM sous KVM, puis le même sous Incus.
2. Lire l'énoncé et le cours, puis éditer un fichier avec Vim dans le SSH.
3. Vérifier Ctrl-W, Ctrl-C et Échap dans Vim ; changer de panneau sans perdre le SSH.
4. Lancer la validation deux fois, vérifier le résultat et l'historique sur l'hôte.
5. Fermer avec F10, vérifier que les machines et les résultats restent disponibles.
6. Rejouer avec un autre --target et vérifier que SSH et check ciblent la même VM.
7. Tester un lab shell, une session VM locale et un lab multimachine ; vérifier le répertoire de travail, les hôtes ouverts et la validation.

Avec `start --immersive`, le précontrôle Zellij précède les étapes de contexte, de diagnostic et de provisionnement.

## Reprendre un lab sans le réinitialiser

Après avoir lancé un lab avec `start` ou `run`, quittez le terminal puis revenez dans le même catalogue :

```bash
dsoxlab resume
dsoxlab resume --immersive
```

La reprise ouvre une **nouvelle session** sur le dernier environnement préparé. Elle ne rejoue ni `setup.yaml`, ni les hooks de services, ni le provisionnement. Le répertoire de travail et les résultats enregistrés restent en place. Le mode immersif réutilise la disposition du lab, y compris les rôles SSH. Il ne restaure pas les processus Vim ou les terminaux fermés.

La trace locale sous XDG state mémorise le lab, la cible et le provider. Pour un lab VM, une modification du state Terraform entraîne un refus prudent, même si elle est sans rapport avec le lab ; les hôtes requis doivent répondre au contrôle SSH existant. Ce contrôle peut refuser un hôte privé uniquement joignable par bastion. Pour un lab shell, le répertoire initial doit toujours exister. Les services déclarés doivent tourner.

La reprise ne concerne que le dernier lab actif lancé avec cette version. Un autre run, clean, reset ou destroy invalide la trace, y compris lorsqu'une opération échoue après son lancement. Aucun changement de cible ou de provider n'est réalisé automatiquement. Une trace absente ou un environnement différent est un refus, jamais un prétexte pour réinitialiser le travail. La trace ne prouve pas l'absence de modifications externes.
