<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/brand/dsoxlab-lockup-dark.svg">
  <img src="docs/assets/brand/dsoxlab-lockup-light.svg" alt="dsoxlab" width="240">
</picture>

# dsoxlab — CLI DevSecOps XL Labs

[![CI](https://github.com/stephrobert/dsoxlab/actions/workflows/ci.yml/badge.svg)](https://github.com/stephrobert/dsoxlab/actions/workflows/ci.yml)
[![OpenSSF Scorecard](https://img.shields.io/ossf-scorecard/github.com/stephrobert/dsoxlab?label=OpenSSF%20Scorecard)](https://securityscorecards.dev/viewer/?uri=github.com/stephrobert/dsoxlab)
[![Conformité Plumber](https://score.getplumber.io/github.com/stephrobert/dsoxlab.svg)](https://score.getplumber.io/github.com/stephrobert/dsoxlab)
[![Licence : Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](./LICENSE)
[![Python](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![Style : ruff](https://img.shields.io/badge/lint-ruff-orange.svg)](https://github.com/astral-sh/ruff)

**Autre langue :** [English](./README.md)

`dsoxlab` transforme des **exercices déclaratifs en environnements
reproductibles, exécutables et vérifiables**. Un catalogue déclare ce qu'il
propose via un `meta.yml` à la racine et un `lab.yaml` par lab ; le moteur
provisionne ce que le lab demande, l'ouvre, et prouve le résultat par des tests
qui lisent l'**état du système** plutôt que les commandes tapées.

Rien de spécifique à un domaine ne vit dans le moteur : il sert aussi bien des
labs Linux, Ansible, Kubernetes que Terraform, et tout autre catalogue qui
respecte le contrat déclaratif. Il score aussi la progression et conserve
l'historique en local, par catalogue.

> Né pour accompagner les tutoriels de
> [www.stephane-robert.info](https://www.stephane-robert.info), et utilisable
> sans eux.

<p align="center">
  <img src="https://raw.githubusercontent.com/stephrobert/dsoxlab/main/docs/demo.gif" alt="dsoxlab tui : ouvrir l'aide, choisir un lab, le lancer, scinder le terminal, lire le challenge, lancer la validation, puis nettoyer le lab" width="820">
</p>

<p align="center">
  <em>Une minute dans l'espace de formation (interface en anglais) : choisir
  un lab, lire le cours, lancer la validation, nettoyer. Le cours est à
  gauche, votre terminal à droite.</em>
</p>

---

## Deux façons d'entrer

| | **Installer l'outil** | **Télécharger l'appliance** |
| --- | --- | --- |
| Pour | Linux, et Windows 11 dans WSL2 (labs `vm` compris) | Windows, ou qui préfère une machine jetable |
| Il faut | Python 3.11+ et `uv` ou `pipx` | VirtualBox ou VMware, et 8 Go de RAM disponibles |
| On obtient | une commande, quelques mégaoctets | une VM Debian 13 avec bureau, Ansible et Terraform, ~450 Mo à télécharger |
| À lire | la section juste en dessous | **[L'appliance](docs/appliance.fr.md)** |

dsoxlab ne fonctionne pas sous macOS pour le moment : ni l'outil, ni
l'appliance.

Sous Linux, installer l'outil est la bonne réponse : télécharger un
demi-gigaoctet pour s'épargner une commande n'a aucun sens, et ce README le dit
plutôt que de vendre les deux à égalité.

<p align="center">
  <img src="https://raw.githubusercontent.com/stephrobert/dsoxlab/main/docs/assets/appliance-bureau.png" alt="« dsoxlab doctor » dans un terminal du bureau de l'appliance, sous VirtualBox" width="820">
</p>

<p align="center">
  <em>L'appliance quelques minutes après l'import : le bureau, 86 labs
  découverts, et le seul choix restant nommé avec la commande qui le règle.</em>
</p>

---

## Installer et jouer, en cinq minutes

Nécessite **Python 3.11+** et [`uv`](https://docs.astral.sh/uv/getting-started/installation/)
ou `pipx` pour l'installer. Rien à cloner, rien à compiler.

```bash
uv tool install dsoxlab      # ou : pipx install dsoxlab
dsoxlab demo                 # installe un catalogue de démonstration d'un lab
cd ~/.local/share/dsoxlab/demo

dsoxlab course premiers-pas     # la leçon
dsoxlab run premiers-pas        # vous dépose dans le répertoire de travail
dsoxlab challenge premiers-pas  # la mission
dsoxlab check premiers-pas      # les tests, et la note
```

Le lab de démonstration a dsoxlab lui-même pour sujet, et ne demande ni VM, ni
conteneur, ni Docker : il tourne partout où dsoxlab tourne.

---

## L'espace de formation

`dsoxlab tui` ouvre les mêmes catalogues et les mêmes labs dans une interface
plein écran, construite sur [Zellij](https://zellij.dev/). Elle est
facultative : chaque écran ci-dessous a son équivalent en ligne de commande, et
les commandes plus haut marchent sans elle.

```bash
dsoxlab doctor --fix --clients   # installe Zellij 0.46.1 dans ~/.local/bin, sans sudo
dsoxlab tui                      # catalogues, labs et compte
```

Choisissez un catalogue, puis un lab, et lancez-le. Le lab s'ouvre dans son
propre onglet : le cours, le challenge et vos résultats à gauche, un terminal
dans le répertoire de travail du lab (ou sur la machine du lab, en SSH) à
droite.

<p align="center">
  <img src="https://raw.githubusercontent.com/stephrobert/dsoxlab/main/docs/assets/tui/catalogs-fr.png" alt="L'écran Catalogues : le catalogue installé, ceux qu'on peut installer, et les actions sur celui qui est sélectionné" width="820">
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/stephrobert/dsoxlab/main/docs/assets/tui/labs-fr.png" alt="L'écran Labs : tous les labs du catalogue actif avec leur score, leur niveau et leur durée, et le détail du lab sélectionné" width="820">
</p>

Les mêmes touches marchent sur tous les écrans :

| Touche | Effet |
| --- | --- |
| `1` à `5` | Catalogues, Labs, Recherche, Paramètres, Journaux |
| `↑` `↓`, Entrée | choisir, ouvrir |
| `s` | lancer le lab sélectionné |
| `1` `2` `3` dans un lab | Cours, Challenge, Résultats |
| `4` dans un lab | valider le lab et afficher la note |
| `h` dans un lab | demander un indice, après avoir vu ce qu'il coûte |
| Alt+q | depuis un lab, revenir à l'espace de formation ; le lab reste ouvert |
| Échap | revenir d'un pas |
| `q` ou F10 | quitter |

Un lab peut aussi s'ouvrir directement, sans l'espace de formation :
`dsoxlab start <lab> --immersive`. Tout ce qui concerne ce mode (souris,
presse-papiers, WSL, second terminal) est dans le
[guide de l'apprenant](docs/learner.fr.md#mode-immersif-expérimental).

---

## Ou : l'appliance, en quatre étapes

Pour Windows, où `uv tool install` n'est pas une option. Aucune
connaissance de la virtualisation n'est nécessaire.

1. **Installez VirtualBox** depuis
   <https://www.virtualbox.org/wiki/Downloads>. L'*Extension Pack* proposé
   n'est pas nécessaire.
2. **Téléchargez le fichier `.ova`** de la dernière
   [release](https://github.com/stephrobert/dsoxlab/releases) qui en porte un,
   et vérifiez son empreinte avec le `SHA256SUMS` publié à côté.
3. **Importez et démarrez** : dans VirtualBox, *Fichier → Importer un appareil
   virtuel*, choisissez le `.ova`, *Terminer*, puis *Démarrer*. Le premier
   démarrage installe dsoxlab, les hyperviseurs et le bureau, puis **redémarre
   tout seul** : comptez cinq à quinze minutes, sans rien taper.
4. **Connectez-vous** avec `student` / `dsoxlab` — la machine exige de changer
   ce mot de passe, qui est public — puis, dans le terminal du bureau :

   ```bash
   dsoxlab demo && cd ~/.local/share/dsoxlab/demo
   dsoxlab course premiers-pas
   ```

Les labs `vm` demandent une étape de plus, la **virtualisation imbriquée**, qui
s'active sur votre ordinateur et non dans la machine : *Configuration → Système
→ Processeur → Activer VT-x/AMD-V imbriqué*, appliance éteinte. `dsoxlab
doctor` le dit s'il manque.

Le détail de chaque étape, les prérequis chiffrés et un tableau de dépannage
sont dans **[la page de l'appliance](docs/appliance.fr.md)**.

---

## Les catalogues

Douze catalogues sont joués par ce moteur, et dsoxlab ne connaît aucun de
leurs sujets : chacun déclare tout dans son propre `meta.yml` et ses
`lab.yaml`. La table ci-dessous est **mesurée sur le disque**, jamais écrite
à la main, parce qu'une liste écrite de six en a caché six autres une fois.

<!-- CATALOGUES:START -->

| Catalogue | Labs | Ce qu'il enseigne |
|---|---:|---|
| [`kubernetes-dsoxlab-training`](https://github.com/stephrobert/kubernetes-dsoxlab-training) | 171 | Kubernetes sur cluster kubeadm, pour CKA, CKAD et CKS |
| [`ansible-training`](https://github.com/stephrobert/ansible-training) | 114 | Ansible, du premier playbook aux collections |
| [`terraform-dsoxlab-training`](https://github.com/stephrobert/terraform-dsoxlab-training) | 105 | Terraform et l'infrastructure as code |
| [`containers-dsoxlab-training`](https://github.com/stephrobert/containers-dsoxlab-training) | 102 | Les conteneurs, Docker, Compose et Swarm |
| [`linux-dsoxlab-training`](https://github.com/stephrobert/linux-dsoxlab-training) | 89 | Administration Linux, RHCSA et LFCS |
| [`publier-service-dsoxlab-training`](https://github.com/stephrobert/publier-service-dsoxlab-training) | 63 | Publier un service web derrière un reverse proxy, avec des certificats automatiques |
| [`gitlab-ci-dsoxlab-training`](https://github.com/stephrobert/gitlab-ci-dsoxlab-training) | 29 | GitLab CI/CD, sur une forge hébergée par vos soins |
| [`rudder-dsoxlab-training`](https://github.com/stephrobert/rudder-dsoxlab-training) | 22 | Rudder : configuration continue et conformité d'un parc |
| [`bdd-dsoxlab-training`](https://github.com/stephrobert/bdd-dsoxlab-training) | 17 | Bases relationnelles : installer, sécuriser, protéger et répliquer PostgreSQL et MySQL |
| [`iam-dsoxlab-training`](https://github.com/stephrobert/iam-dsoxlab-training) | 16 | Gestion des identités et des accès, avec Keycloak et un annuaire |
| [`applications-ia-dsoxlab-training`](https://github.com/stephrobert/applications-ia-dsoxlab-training) | 14 | Sécuriser et gouverner les applications générées par IA : classer, cadrer, vibe coder avec méthode |
| [`dev-pour-ops-dsoxlab-training`](https://github.com/stephrobert/dev-pour-ops-dsoxlab-training) | 14 | Le développement pour les Ops, autour d'un outil hérité |
| [`cloud-dsoxlab-training`](https://github.com/stephrobert/cloud-dsoxlab-training) | 13 | Le cloud, pratiqué contre un émulateur local |
| [`devsecops-dsoxlab-training`](https://github.com/stephrobert/devsecops-dsoxlab-training) | 13 | DevSecOps, une application durcie version après version |
| [`artefacts-dsoxlab-training`](https://github.com/stephrobert/artefacts-dsoxlab-training) | 11 | Dépôts d'artefacts : héberger, sécuriser, signer et servir paquets et images |
| [`mlops-dsoxlab-training`](https://github.com/stephrobert/mlops-dsoxlab-training) | 7 | MLOps : reproduire, livrer et exploiter un modèle |
| [`python-dsoxlab-training`](https://github.com/stephrobert/python-dsoxlab-training) | 7 | Python, la construction pas à pas d'un outil de sécurité |
| [`proxmox-dsoxlab-training`](https://github.com/stephrobert/proxmox-dsoxlab-training) | 6 | Proxmox VE : installer, exploiter, sécuriser et automatiser un hyperviseur |
| [`cicd-dsoxlab-training`](https://github.com/stephrobert/cicd-dsoxlab-training) | 5 | Les pipelines CI/CD, sur une forge locale et sans compte en ligne |
| [`github-actions-training`](https://github.com/stephrobert/github-actions-training) | 1 | GitHub Actions, des workflows rejoués en local |

_819 labs dans 20 catalogues, comptés sur les dépôts publiés (`labs/**/lab.yaml` de leur branche par défaut). Cette table est générée par `scripts/gen-catalogues.py` depuis `src/dsoxlab/templates/catalogues.yml`, le manifeste que lit `dsoxlab catalog list` ; aucun chiffre n'y est écrit à la main._

<!-- CATALOGUES:END -->

---

## Remettre votre résultat

Une preuve de ce que vous avez fait existe sous trois formes, et **aucune ne
part d'elle-même** : ni `check`, ni `submit` n'envoie quoi que ce soit.

```bash
dsoxlab submit <id>             # affiche un lien qui porte le résultat
dsoxlab export -o preuve.json   # la même preuve en fichier, portail ou pas
```

Quand un catalogue déclare un compte où se synchroniser, trois commandes
apparaissent :

```bash
dsoxlab login     # se connecter au portail que le catalogue déclare
dsoxlab push      # envoyer vos tentatives, fusionnées avec ce que le compte porte
dsoxlab logout    # oublier la session locale
```

`push` est la seule commande qui écrive sur votre compte, et elle n'écrit rien
quand le compte porte déjà exactement vos tentatives. La connexion est un flux
OAuth standard avec PKCE, et la session est liée au portail qui l'a émise : un
catalogue ne peut pas désigner un compte qui n'est pas le sien.

Ces trois commandes exigent un bloc `learning.sync` dans le `meta.yml` du
catalogue. **Aucun catalogue public n'en déclare aujourd'hui** : elles disent
donc qu'il n'y a nulle part où se connecter et nomment `dsoxlab export`, plutôt
que d'échouer obscurément.

---

## Docker et Incus sur la même machine

**Symptôme.** Une VM Incus reçoit une adresse mais ne sort pas sur Internet en
IPv4 : `apt` ou un téléchargement depuis GitHub expire, alors qu'un site qui
répond en IPv6, comme PyPI, fonctionne. `dsoxlab doctor --fix --zellij` s'arrête
alors sur `urlopen error timed out`, parce que GitHub n'a pas d'adresse IPv6.

**Cause.** Quand c'est Docker qui active le transfert IP au démarrage, il passe
la politique de la chaîne iptables `FORWARD` à `DROP` (Docker 28 et suivants).
Le trafic du pont Incus est alors jeté. Tout dépend de l'ordre de démarrage :
une machine où autre chose, un réseau libvirt par exemple, active le transfert
avant Docker garde `ACCEPT` et n'est pas touchée.

**Vérifier.**

```bash
sudo iptables -S FORWARD | head -1   # -P FORWARD DROP : la machine est touchée
incus network list                   # le nom du pont, incusbr0 par défaut
```

**Corriger tout de suite** (perdu au prochain redémarrage) :

```bash
sudo iptables -I DOCKER-USER -i incusbr0 -j ACCEPT
sudo iptables -I DOCKER-USER -o incusbr0 -m conntrack --ctstate RELATED,ESTABLISHED -j ACCEPT
```

**Corriger durablement :** demander à Docker de ne plus toucher à la politique.
Ajoutez `"ip-forward-no-drop": true` dans `/etc/docker/daemon.json` (en gardant
les clés déjà présentes), puis redémarrez Docker et rétablissez la politique une
fois :

```bash
sudo systemctl restart docker
sudo iptables -P FORWARD ACCEPT
```

La machine transfère alors entre ses interfaces comme avant Docker 28. Si vous
préférez garder `DROP` pour tout le reste, gardez plutôt les deux règles
`DOCKER-USER` et rendez-les persistantes avec l'outil de pare-feu de votre
distribution.

---

## Documentation

Chaque page nomme son public dès ses premières lignes, et
[l'index](docs/README.fr.md) les répertorie toutes.

| Je veux… | Lire |
| --- | --- |
| Installer dsoxlab, jouer des labs, comprendre ma note | **[Pour l'apprenant](docs/learner.fr.md)** |
| Remettre un résultat : un lien, un fichier, ou un compte où `push` | [Pour l'apprenant](docs/learner.fr.md#remettre-votre-résultat) |
| Jouer des labs sous Windows, sans rien installer | **[L'appliance](docs/appliance.fr.md)**, une VM prête à jouer |
| Écrire mon propre catalogue de labs | **[Pour l'auteur de catalogue](docs/catalog-author.fr.md)**, puis [le contrat v1](docs/contract-v1.fr.md) champ par champ |
| Monter les machines dont les labs ont besoin | **[Pour le formateur](docs/trainer.fr.md)** |
| Obtenir des VM jetables, sans aucun exercice à écrire | [L'infrastructure sans labs](docs/infra-only.fr.md) |
| Appeler dsoxlab depuis un script ou une CI, et décider sur le résultat | [Les codes de sortie](docs/exit-codes.fr.md), puis [la sortie machine](docs/machine-output.fr.md) pour `--json` |
| Savoir où dsoxlab écrit sur mon disque | [Où dsoxlab écrit](docs/files.fr.md) |
| Voir toutes les commandes | [Référence des commandes](docs/commands.fr.md), produite par la CLI |

Dans le terminal, `dsoxlab fullhelp` affiche le guide complet de la plateforme,
en anglais comme en français.

---

## Pourquoi dsoxlab

- **Un moteur, plusieurs catalogues.** Une seule CLI pilote tous les dépôts de
  formation. On ajoute un domaine en écrivant un `meta.yml`, pas en modifiant
  l'outil.
- **La validation prouve, elle ne fait pas confiance.** Les labs sont évalués
  sur l'**état réel du système** (`pytest-testinfra`) et, quand le sujet le
  justifie, sur la **persistance après reboot**, le piège qui fait échouer les
  candidats RHCSA/LFCS.
- **Deux runtimes.** Un lab se joue soit dans un **shell** sur votre machine,
  soit dans une **vm** provisionnée pour vous. Quel backend sert cette VM
  (KVM/libvirt, Incus, Outscale) est la décision du catalogue, pas celle du lab.
- **Une progression qui persiste, par catalogue.** Scores, coûts des indices et
  historique sont conservés dans le catalogue lui-même : deux catalogues ne
  mélangent jamais leurs historiques.
- **Expérience bilingue.** Chaque chaîne affichée existe en anglais et en
  français (`DSOXLAB_LANG=en|fr`).

---

## Contribuer

```bash
git clone https://github.com/stephrobert/dsoxlab.git
cd dsoxlab
uv tool install --editable .
```

Voir [CONTRIBUTING.fr.md](./CONTRIBUTING.fr.md) pour l'installation de
développement, les contrôles de qualité et les règles non négociables (le moteur
reste neutre vis-à-vis du domaine, toute chaîne affichée passe par `_()` dans
les deux langues).

---

## Sécurité

La posture de sécurité est appliquée, pas seulement affichée : chaque workflow
est scanné par son propre outillage à chaque push et pull request.

- **GitHub Actions durcies.** Chaque action est épinglée par SHA de commit
  complet, le token par défaut n'a aucune permission (chaque job demande le
  strict minimum), et `checkout` ne persiste jamais les identifiants.
- **[zizmor](https://github.com/zizmorcore/zizmor)** analyse statiquement les
  workflows à chaque PR (`ci.yml`).
- **[Plumber](https://getplumber.io)** valide la CI/CD contre une politique de
  confiance (`.plumber.yaml`) au seuil de conformité 100%, et publie le badge de
  score (`plumber.yml`).
- **[OpenSSF Scorecard](https://securityscorecards.dev)** suit la posture
  supply-chain (`scorecard.yml`).
- **Publication PyPI de confiance (OIDC).** Les releases ne portent aucun token
  durable et embarquent des attestations
  [PEP 740](https://peps.python.org/pep-0740/) (`release.yml`).
- **Scan de secrets en pre-commit.** TruffleHog et la détection de clés privées
  tournent en local avant chaque commit (voir [CONTRIBUTING.fr.md](./CONTRIBUTING.fr.md)).

Pour signaler une vulnérabilité, suivez [SECURITY.fr.md](./SECURITY.fr.md).

La marque et ses fichiers sont documentés dans
[docs/brand.fr.md](./docs/brand.fr.md) ; **le nom et le logo ne sont pas
couverts par la licence Apache 2.0**.

## Remerciements

Plusieurs personnes extérieures au projet ont amélioré dsoxlab en remontant ce
sur quoi elles butaient, avec le diagnostic et souvent le correctif. Nommer ce
que chaque retour a changé paraît plus utile qu'une liste de pseudonymes.

**[@cedric-ribier](https://github.com/cedric-ribier)** est le plus persévérant,
et quatre versions viennent de ses remontées :

- `doctor` ne peint plus en rouge une installation saine à cause de tailles de
  disque nominales (0.1.94). Il a écrit que l'information était *déroutante*,
  ce qui était exactement le défaut : le contrôle comparait un maximum déclaré à
  une mesure ;
- le provisionnement KVM fonctionne de nouveau sur **libvirt 8** (0.1.92). Il a
  reproduit le défaut `os.firmware` du provider libvirt, documenté le
  contournement en amont, et c'est ce qui a rendu un correctif possible sur trois
  versions de libvirt ;
- l'agent Incus est installé sur AlmaLinux, dont le noyau RHEL n'a pas le driver
  9p, et l'attente de disponibilité des hôtes est devenue réglable (0.1.41). Les
  deux depuis un seul rapport, testé sur trois hôtes ;
- `doctor` nomme l'absence de virtualisation imbriquée au lieu de renvoyer au
  BIOS qu'une machine virtuelle n'a pas (0.1.95). Cela vient de son travail sur
  une image prête à l'emploi, discuté dans
  [#91](https://github.com/stephrobert/dsoxlab/issues/91).

**Et l'appliance elle-même est son idée.** Il ne l'a pas demandée : il l'avait
déjà **construite de bout en bout**, puis documentée dans
[#91](https://github.com/stephrobert/dsoxlab/issues/91). Celle que dsoxlab
publie aujourd'hui s'inspire directement de la sienne — l'idée comme la
démarche. C'est la contribution la moins visible dans un journal des
modifications et la plus structurante pour le produit : sans elle, il n'y
aurait rien à proposer à qui travaille sous Windows.

**[@Gedd18](https://github.com/Gedd18)** a trouvé que le `conftest.py` du
catalogue de labs ne se chargeait plus dès qu'aucun provider d'infrastructure
n'était résolu, ce qui bloquait en silence **tous les labs `shell`**, c'est-à-dire
les premiers qu'un apprenant joue. Sa traceback est ce qui a transformé une
chasse en correctif de cinq minutes.

**[@VictorVare](https://github.com/VictorVare)** a diagnostiqué deux labs dont
l'état de départ était inutilisable : un port 80 fermé sur un backend, et un port
LDAP fermé. Dans les deux cas, il a distingué `No route to host` de
`Connection refused` et d'une expiration, ce qui a nommé la cause au lieu de nous
laisser hésiter entre HAProxy, SELinux et le pare-feu.

Si vous butez sur quelque chose, le rapport vaut mieux que le contournement :
`dsoxlab support --issue` remplit le diagnostic pour vous.

## Licence et attribution

Distribué sous **licence Apache 2.0**, voir [LICENSE](./LICENSE) et
[NOTICE](./NOTICE).

Vous pouvez utiliser, partager et adapter ce projet, y compris à des fins
commerciales, **à condition de créditer Stéphane Robert et de renvoyer par un
lien vers <https://www.stephane-robert.info>**, en indiquant si des
modifications ont été apportées. Apache-2.0 conserve ces deux mêmes obligations,
l'attribution et la mention des modifications, et y ajoute une concession de
brevet explicite.

Jusqu'à la version **0.1.12** incluse, dsoxlab était distribué sous Creative
Commons Attribution 4.0 (CC BY 4.0). Cette concession est irrévocable : ces
versions restent disponibles sous CC BY 4.0. À partir de la **0.1.13**, le
projet passe sous Apache-2.0 : les licences Creative Commons ne sont pas conçues
pour du logiciel, et celle-ci laissait la question des brevets ouverte tout en
faisant classer le paquet en `Other/NOASSERTION` sur PyPI.

© 2026 Stéphane Robert.
