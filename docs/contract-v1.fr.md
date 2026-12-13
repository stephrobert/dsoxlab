# Le contrat déclaratif, version 1

**Public :** les auteurs de catalogue. Le mode d'emploi autour de cette
référence est [Pour l'auteur de catalogue](./catalog-author.fr.md).

**Langue :** [English](./contract-v1.md) · [Français](./contract-v1.fr.md)

`meta.yml` et `lab.yaml` sont l'interface publique de dsoxlab. C'est ce
qu'écrit un auteur de catalogue, et c'est la seule chose qui relie son dépôt à
l'outil. Cette page fige ce que la version 1 de cette interface garantit.

Deux schémas JSON décrivent le même contrat pour ton éditeur et pour ta CI :
[`schemas/meta.schema.json`](../schemas/meta.schema.json) et
[`schemas/lab.schema.json`](../schemas/lab.schema.json). Un test les confronte
au parseur, ils ne peuvent donc pas dériver du code en silence.

---

## `schema_version`

Les deux fichiers acceptent un entier `schema_version` à leur racine.

```yaml
schema_version: 1
repo:
  id: ma-formation
  category: mon-domaine
```

| Situation | Ce que fait dsoxlab |
| --- | --- |
| Champ absent (tous les catalogues existants) | Lu en version **1**. Rien à changer. |
| `schema_version: 1` | Lu en version 1. |
| `schema_version:` laissé vide | Lu en version 1 : une valeur vide vaut une absence. |
| Une version plus récente que l'outil, dans un `lab.yaml` | Le lab est **écarté**, et un message nomme le fichier, la version et la réparation. Le reste du catalogue est servi normalement. |
| Une version plus récente que l'outil, dans `meta.yml` | La commande **s'arrête**. Le `meta.yml` décrit tout le catalogue : le lire de travers rendrait tout le reste douteux. |
| Tout ce qui n'est pas un entier YAML supérieur ou égal à 1 | Refusé, et `dsoxlab validate-structure` nomme le fichier et la valeur. |

La lecture est volontairement stricte là où le reste du contrat est tolérant :
`"1"`, `1.0` et `true` sont refusés. Un numéro de version n'est pas une mesure
qu'on arrondit : `1.5` deviendrait `1` sans un mot, et c'est précisément le
silence que ce champ existe pour supprimer.

`dsoxlab validate-structure` lit `schema_version` **directement sur le disque**,
avant la découverte. Cela compte : tous les autres contrôles itèrent sur des
labs déjà chargés, donc un fichier que le parseur rejette traverse d'ordinaire
la validation sans un mot. Celui-ci le voit.

> **À ne pas confondre avec la version de la sortie JSON.** `dsoxlab list-labs
> --json` produit un document qui porte son propre champ `schema`. Celui-là
> versionne ce que dsoxlab **écrit** pour d'autres programmes ; `schema_version`
> versionne ce que dsoxlab **lit** d'un catalogue. Deux contrats, deux publics,
> deux rythmes. On ne les incrémente jamais ensemble par réflexe.

---

## `meta.yml`, à la racine du dépôt

Seul `repo.id` est obligatoire. `repo.category` est devenu optionnel en 0.1.88,
et `validate-structure` le réclame dès qu'un `lab.yaml` existe. Un dépôt dont tous les
labs sont `shell` n'a aucun bloc `infra:`, et c'est un cas prévu, pas un oubli.

### `repo` (obligatoire)

| Champ | Obligatoire | Type | Remarques |
| --- | --- | --- | --- |
| `id` | **oui** | chaîne | Slug du dépôt. Sert d'espace de noms au répertoire d'état et aux conteneurs de services. |
| `category` | non | chaîne | Libre. Devient la `section` par défaut de chaque lab. dsoxlab ne connaît aucune liste de domaines. Optionnelle depuis 0.1.88 : un dépôt qui ne provisionne que de l'infrastructure n'a aucun lab à ranger. `validate-structure` la réclame dès qu'un `lab.yaml` existe, car un lab qui ne pose pas sa propre `section` en hériterait une vide et resterait introuvable par `list-labs --section`. Voir [l'infrastructure sans labs](./infra-only.fr.md). |
| `title` | non | chaîne | Nom lisible. |
| `blog_url` | non | chaîne | Page d'accueil du cours en ligne. |
| `description` | non | chaîne | Un paragraphe. |
| `issues_url` | non | chaîne | Où déposer une issue qui concerne **ce catalogue** et non le moteur. Lu par `dsoxlab support --issue`. Sans lui, l'outil retombe sur le remote `origin` du dépôt, ce qui suppose un remote portant ce nom et un hébergeur dont les issues vivent sous `<dépôt>/issues`. Comme `doc_url`, il passe par [la politique d'URL](./security.fr.md) : `http`/`https` seulement, un hôte, pas de `utilisateur:motdepasse@`. Une valeur refusée retombe sur le remote. |

### `learning` (optionnel)

Où ce catalogue attend qu'on remette une preuve d'apprentissage. Un bloc racine
plutôt qu'un champ de plus sous `repo:` : la remise n'est pas l'identité du
dépôt, et ce qui viendra ensuite — une page de reprise, un format attendu —
tiendra ici sans étaler `repo.*` davantage.

| Champ | Obligatoire | Type | Remarques |
| --- | --- | --- | --- |
| `portal_url` | non | chaîne | URL de remise, en `https`. Voir [la politique du portail](./security.fr.md). |
| `sync` | non | dictionnaire | L'API de synchronisation qu'emploient `dsoxlab login` et `dsoxlab push`. Voir plus bas. |

```yaml
learning:
  portal_url: https://formation.example.org/mon-apprentissage/
  sync:
    protocol: learner-sync/1
    api: https://api.example.org
    issuer: https://issuer.example.org
    oauth_domain: https://connexion.example.org
    client_id: 0123456789abcdefghijkl
    callback_url: https://formation.example.org/auth/cli/
```

**`learning.sync`** déclare où `dsoxlab push` remet les preuves sans navigateur.
Absent par défaut : `dsoxlab login` et `dsoxlab push` disent alors que ce
catalogue ne déclare aucune synchronisation, et rien ne quitte la machine. Un
envoi exige trois choses à la fois, dont deux manquent par défaut : ce bloc, un
`dsoxlab login`, et un `dsoxlab push` tapé par l'apprenant.

| Champ | Remarques |
| --- | --- |
| `protocol` | Le contrat que parle le portail. Seul `learner-sync/1` est implémenté ; toute autre valeur fait refuser `push` en nommant ce qui est attendu. |
| `api` | Racine de l'API, en `https`. Les chemins viennent du protocole. |
| `issuer` | L'issuer OIDC, en `https`. Il identifie le portail et nomme le fichier de session local. Distinct d'`oauth_domain`. |
| `oauth_domain` | Racine des points d'entrée OAuth (`/oauth2/authorize`, `/oauth2/token`), en `https`. |
| `client_id` | Identifiant du client OAuth **public** dédié à la CLI (PKCE, sans secret). Pas le client du site. |
| `callback_url` | La page `https` où revient l'autorisation quand aucun retour local n'est possible ; l'apprenant colle le code qu'elle affiche. |
| `callback_port` | Port fixe de l'adresse de retour locale, quand le fournisseur en accepte une. |

Quatre adresses publiques et un identifiant de client public : c'est pour cela
que ce bloc peut vivre dans un dépôt versionné. Les descriptions complètes sont
dans [`schemas/meta.schema.json`](../schemas/meta.schema.json).

**Ce que `portal_url` ne dit pas.** Elle ne dit pas que dsoxlab envoie quoi que
ce soit : seuls `sync`, un `login` et un `push` réunis le font. Elle ne dit pas que le portail est joignable
depuis la machine où l'outil tourne, ni que le navigateur y tourne aussi : un
apprenant dans WSL, dans une VM ou derrière SSH lit un lien et décide. Et elle ne
dit pas que ce portail est approuvé par qui que ce soit — il est *déclaré par ce
catalogue*, et c'est ainsi que la CLI le présente.

Un catalogue sans ce bloc continue de fonctionner, et rien ne s'affiche. Deux
catalogues peuvent déclarer deux portails différents ; le moteur ne porte aucune
adresse par défaut et aucun domaine qui lui soit propre.

`https` seulement. L'exception, pour qui écrit un portail : avec
`DSOXLAB_PORTAL_LOCAL=1`, une URL en `http` vers `localhost`, `127.0.0.1` ou
`[::1]` est acceptée — et rien d'autre, même la variable posée. Cette décision
appartient à la machine qui joue le lab, jamais au catalogue.

**Rien d'autre n'a sa place dans `learning`** : pas de jeton, de clé d'API, de
cookie, d'en-tête d'autorisation, de secret client, de webhook ni de commande. Un
dépôt versionné n'est pas un endroit où poser un secret, et un catalogue ne donne
pas d'ordres au moteur.

### `infra` (optionnel, exigé par `runtime: vm`)

| Champ | Obligatoire | Type | Défaut | Remarques |
| --- | --- | --- | --- | --- |
| `provider` | non | chaîne **ou** liste de chaînes | `kvm` | Providers empaquetés dans l'outil : `kvm`, `incus`, `outscale`. Une liste signifie que l'apprenant choisit. |
| `bootstrap` | non | chaîne | | Playbook du **socle du catalogue**, joué une fois à la fin de `provision`, avant tout lab. Voir plus bas. |
| `autostart` | non | booléen | `false` | Démarre les machines (domaines kvm, instances incus) avec l'hôte. Seul le booléen YAML `true` l'active. Coupé par défaut depuis 0.9.5 : avant, toutes les VM de tous les catalogues remontaient à chaque redémarrage de l'hôte. Le réseau libvirt, lui, démarre toujours avec l'hôte. |
| `network` | non | chaîne | | Réseau que rejoignent les VM, dédié à ce dépôt. **Sa longueur est bornée**, voir plus bas. |
| `cidr` | non | chaîne | | Sous-réseau de ce réseau. |
| `hosts` | non | liste de mappings | `[]` | Les VM. Voir ci-dessous. |
| `optional_hosts` | non | liste de mappings | `[]` | VM montées seulement pour les labs qui les citent. Depuis 0.9.0. Voir ci-dessous. |
| `providers` | non | mapping | `{}` | Surcharges par provider, lues par le module Terraform correspondant. Valeurs libres : chaque provider a ses variables. Voir ci-dessous celles que lisent les templates empaquetés. |

Résolution du provider, première règle gagnante : `DSOXLAB_PROVIDER`, puis le
contexte de session posé par `dsoxlab use --provider`, puis une chaîne brute ou
une liste à un seul élément. Non résolu n'est pas une erreur : seules les
commandes d'infrastructure en exigent un.

#### Quelle longueur `network` peut faire

Le noyau Linux refuse un nom d'interface réseau de plus de **15 caractères**
(`IFNAMSIZ` vaut 16, terminateur compris). Les deux providers locaux créent une
telle interface, et chacun dérive son nom autrement :

| Provider | Nom du pont | Marge pour `network` |
| --- | --- | --- |
| `kvm` | `virbr-` + `network` dont chaque `lab-` est retiré | **9 caractères** après un préfixe `lab-`, 9 au total sans lui |
| `incus` | `network`, tel quel | 15 caractères |
| `outscale` | aucune interface sur ce poste | non bornée ici |

Un `bridge_name` sous `infra.providers.<provider>` remplace la dérivation, et la
limite porte alors sur ce nom.

Cela compte parce que le nom du pont est **calculé** : il n'apparaît nulle part
dans votre `meta.yml`. Un nom trop long échouait pendant le `terraform apply` —
*après* le téléchargement de l'image de base — sur un `Numerical result out of
range` qui ne nomme ni le pont, ni la limite, ni le champ qui l'a produit. Depuis
la 0.1.100, `dsoxlab provision` refuse avant de travailler et `dsoxlab doctor` le
signale, tous deux en nommant le pont calculé et la longueur que votre nom de
réseau doit respecter.

### `infra.bootstrap` — le socle du catalogue

Certains catalogues ont besoin d'une base coûteuse avant que le moindre lab ait un
sens : un cluster kubeadm, une base de données peuplée, un annuaire, un registre
d'artefacts. Cette base appartient au **catalogue**, à aucun lab en particulier.

```yaml
infra:
  provider: [kvm]
  network: lab-k8s
  cidr: 10.10.50.0/24
  bootstrap: bootstrap.yaml     # joué une fois, à la fin de provision
  hosts:
    - name: k8s-cp.lab
      distro: ubuntu24
```

Le playbook est joué **à la fin de `provision`**, une fois les hôtes joignables,
sur l'inventaire que dsoxlab génère — il cible donc `all` ou `labenv`, jamais
`lab_target`, qui appartient à un lab.

| Propriété | Ce que cela veut dire pour vous |
| --- | --- |
| **joué une fois** | le contenu du **fichier** playbook est empreint ; tant que cette empreinte tient, `provision` ne le rejoue pas. Un rôle ou un `import_playbook` qu'il tire ne change rien à l'empreinte : `provision --bootstrap` est alors la voie pour le rejouer |
| **rejoué quand il change** | la seule chose utile à faire d'un socle qui a changé |
| **`provision --bootstrap`** | le rejoue sur demande, après un `destroy` partiel par exemple |
| **doit être idempotent** | il est rejoué, donc il doit constater plutôt que réinstaller |
| **un échec fait échouer `provision`** | code de sortie `11`. Les machines sont debout et ne sont pas utilisables : les labs supposent cette base |

**Le point de reprise devient le bon, gratuitement.** `run` le prend juste avant
`setup.yaml`, donc après le socle. Un `reset` de lab ramène désormais à un cluster
sain plutôt qu'à une machine nue.

Déclaré et absent du disque ? `validate-structure` le dit, et `provision` refuse
de conclure. Le chemin est relatif à la racine du dépôt ; un chemin absolu ou
contenant `..` est refusé — le contrat décrit un catalogue, il ne désigne pas des
fichiers de la machine.

### `infra.providers.<provider>`

Contenu libre, transmis tel quel au module Terraform du provider concerné. Une
clé mérite d'être nommée, parce qu'une machine neuve en a besoin :

| Champ | Provider | Obligatoire | Type | Défaut | Remarques |
| --- | --- | --- | --- | --- | --- |
| `storage_pool` | `kvm` | non | chaîne | `default` | Pool libvirt où sont créés les volumes. |

Le défaut est précisément ce qu'une installation de libvirt ne fournit pas
toujours : sur une Ubuntu 24.04 fraîche, `virsh pool-list --all` est vide, et
`provision` s'arrête sur un `Pool Not Found` brut de Terraform. Deux issues,
toutes deux prévues : créer le pool `default` (`dsoxlab doctor` affiche les
quatre commandes), ou pointer cette clé sur un pool que l'on possède déjà. Ne
jamais éditer le template empaqueté.

```yaml
infra:
  provider: kvm
  providers:
    kvm:
      storage_pool: labs-pool
```

### `infra.hosts[]`

| Champ | Obligatoire | Type | Défaut | Remarques |
| --- | --- | --- | --- | --- |
| `name` | **oui** | chaîne | | FQDN. Tout `runtime.targets[].host` et toute valeur de `roles` d'un lab doivent figurer ici. |
| `distro` | non | chaîne | | Pilote l'image et le cloud-init. Empaquetés aujourd'hui : `alma10`, `alma9`, `ubuntu26`, `ubuntu24`, `ubuntu22`, `debian13`, `debian12`. |
| `role` | non | chaîne | | Libre, exposé en host_var Ansible. |
| `ram_mb` | non | entier | `1024` | |
| `vcpu` | non | entier | `1` | |
| `disk_gb` | non | entier | `10` | |
| `extra_disk_gb` | non | entier | `0` | Deuxième disque, pour les labs qui exigent un vrai périphérique bloc (partitionnement, LVM, RAID). |
| `ip` | non | chaîne | | **Historique.** Les adresses viennent du provider et sont injectées dans l'inventaire généré. Ne pas les déclarer. |

### `infra.optional_hosts[]` : les hôtes de quelques labs

Certains labs ont besoin de machines que le reste du catalogue n'utilise
jamais : trois plans de contrôle derrière un répartiteur de charge pour un lab
de haute disponibilité, par exemple. Les ajouter à `hosts` les ferait tourner
chez tous les apprenants, et ferait dépasser au catalogue la mémoire d'un poste
modeste pour deux labs seulement.

`optional_hosts` les déclare une fois, avec **les mêmes champs** que `hosts` :

```yaml
infra:
  hosts:
    - name: k8s-cp.lab
      distro: ubuntu24
  optional_hosts:
    - name: k8s-cp2.lab
      distro: ubuntu24
      ram_mb: 2560
      vcpu: 2
    - name: k8s-lb.lab
      distro: ubuntu24
      ram_mb: 512
```

Un lab s'en sert en le citant, comme n'importe quel hôte : dans
`runtime.targets[].host` ou dans `roles`. Rien d'autre ne se déclare dans le
`lab.yaml`.

| Moment | Ce que devient un hôte optionnel |
| --- | --- |
| `provision` (sans `--host`) | pas monté ; s'il tourne déjà, il est gardé |
| `run` ou `start` d'un lab qui le cite | monté s'il ne répond pas encore, puis le socle du catalogue y est joué |
| `clean`, `reset` | gardé : reconstruire plusieurs machines à chaque essai coûte des minutes |
| `destroy --optional-hosts` | retiré, et lui seul : les hôtes communs et leur socle restent |
| `destroy` | retiré avec tout le reste |
| `doctor` seul | pas compté dans la mémoire du catalogue ; `start <lab>` le compte quand ce lab en a besoin |

**Les adresses ne bougent pas.** L'adresse d'un hôte dérive de sa position dans
la liste complète, hôtes communs d'abord, optionnels ensuite. Déclarer un hôte
optionnel ne décale donc aucune machine commune, et monter un hôte optionnel
sans son voisin ne décale ni l'un ni l'autre.

`hosts` et `optional_hosts` partagent les mêmes noms : `validate-structure`
refuse un nom déclaré deux fois (`hote_en_double`).

### `sections[]` (optionnel)

| Champ | Obligatoire | Type | Remarques |
| --- | --- | --- | --- |
| `id` | **oui** | chaîne | Slug de la section. |
| `title` | non | chaîne | Affiché comme nom de bloc. |
| `description` | non | chaîne | Une ligne courte. |
| `labs` | non | liste de chaînes | Chemins relatifs à `<dépôt>/labs/`, dans l'ordre pédagogique. |

`sections` ordonne et nomme les blocs. Il ne décide jamais de l'existence d'un
lab : celle-ci tient à la présence de `labs/**/lab.yaml`, et le rattachement se
fait sur le chemin, jamais sur l'identifiant du lab.

### `meta.<langue>.yml`

Un `meta.fr.yml` posé à côté de `meta.yml` surcharge `repo.title`,
`repo.description`, `sections[].title` et `sections[].description` pour cette
langue, **et rien d'autre**. Toute autre clé y est ignorée, `labs` compris :
l'ordre pédagogique vit dans `meta.yml` et ne se traduit pas.

Les sections sont appariées par **`id`**, jamais par position : une section
insérée en tête de `meta.yml` décalerait sinon toutes les traductions
suivantes, en silence.

```yaml
# meta.yml — le fichier de base est en anglais, comme partout dans le contrat
sections:
  - id: getting-started
    title: Discover the tool
```

```yaml
# meta.fr.yml
sections:
  - id: getting-started
    title: Découvrir l'outil
```

C'est la même convention par fichier que `lab.<langue>.yaml` et
`course.<langue>.yaml`. Un suffixe de langue par champ (`title_en:`) ne fait
**pas** partie du contrat et n'est lu par personne : `dsoxlab
validate-structure` le signale.

---

## `lab.yaml`, un par lab

### Racine

| Champ | Obligatoire | Type | Défaut | Remarques |
| --- | --- | --- | --- | --- |
| `id` | **oui** | chaîne | | Unique dans le dépôt. La clé de la CLI. |
| `title` | **oui** | chaîne | | Titre anglais. |
| `level` | **oui** | chaîne | | Libre, jamais validé contre une liste. |
| `skills` | **oui** | liste de chaînes | | Ne doit pas être vide. |
| `distros` | **oui** | liste de chaînes | | Ne doit pas être vide. |
| `doc_url` | **oui** | chaîne | | `http(s)` uniquement, et recontrôlée à l'affichage : voir [la politique d'URL](./security.fr.md). La leçon en anglais ; `lab.<langue>.yaml` peut donner la même leçon dans sa langue. |
| `section` | non | chaîne | `repo.category` | Déclarée, elle est **toujours** conservée — y compris quand sa valeur se trouve nommer un domaine technique. |
| `description` | non | chaîne | `""` | |
| `track` | non | liste de chaînes | `[]` | |
| `difficulty` | non | chaîne | `beginner` | Jamais validé, seulement affiché. |
| `estimated_time` | non | chaîne | `30m` | Seulement affiché. |
| `certification_tags` | non | liste de chaînes | `[]` | Libre : l'outil reste agnostique du domaine. |
| `lab_type` | non | énuméré | `lab` | `lab`, `challenge`, `capstone` ou `validation`. Les trois premiers supposent un apprenant qui fait ; le quatrième non — voir plus bas. |
| `exam_passing_score` | non | entier | `0` | Seuil de réussite d'un examen blanc, en **pourcentage** du barème. Voir plus bas. |
| `prerequisites` | non | liste de chaînes | `[]` | Identifiants des labs que celui-ci suppose joués. Écrit pour les capstones. Voir plus bas. |
| `transfer_of` | non | chaîne | absent | Identifiant du lab du même catalogue dont ce lab est une variante de transfert. Voir plus bas. |
| `criteria` | non | liste de mappings | `[]` | Nomme les critères du lab : `{id, tests, label}`. Voir plus bas. |
| `feedback` | non | énuméré | selon `lab_type` | Ce que `check` montre d'un critère raté : `full`, `first-line` ou `verdict`. Voir plus bas. |
| `status` | non | énuméré | `published` | `published` ou `draft`. Un brouillon est poussé mais pas proposé aux apprenants. Voir plus bas. |
| `bloc` | non | entier | dérivé | Normalement **pas écrit** : dérivé de `meta.yml` `sections[].labs[]`. |
| `bloc_order` | non | entier | dérivé | Même remarque. |
| `runtime` | non | mapping | défauts shell | Voir ci-dessous. |
| `validation` | non | mapping | voir plus bas | Purement déclaratif. |

`id`, `title` et `level` sont exigés par le **parseur** : sans eux, le fichier
n'est pas un lab. `skills`, `distros` et `doc_url` sont exigés par
`dsoxlab validate-structure` : le fichier se lit sans eux, mais le lab n'est pas
publiable.

### `criteria` et `feedback`

Sans `criteria`, chaque fonction de test est son propre critère, identifié par
son identifiant pytest sans le chemin du fichier (`test_pair[2]`). Déclarez des
critères pour leur donner un nom stable et un libellé, et pour regrouper
plusieurs tests sous un même id :

```yaml
criteria:
  - id: ssh-durci
    label: SSH is hardened            # anglais ; lab.fr.yaml le surcharge
    tests: [test_root_login_off, test_password_auth_off]
feedback: first-line
```

`id` respecte `[\w.:\[\]-]{1,128}` et c'est lui que l'export de preuves porte.
`tests` liste des **noms de fonction de test** (sans chemin, sans cas
paramétré) de `challenge/tests/` ; un test appartient à un critère au plus. Un
critère qui regroupe plusieurs tests est *satisfait* seulement si tous le sont,
*non satisfait* dès qu'un seul ne l'est pas, *non évalué* si l'un a été bloqué
et qu'aucun n'a échoué, et *sauté* sinon (tous sautés, ou satisfaits et sautés
mêlés). Un critère déclaré dont aucun test n'a tourné n'apparaît pas. Les
libellés se surchargent par `id` dans `lab.<lang>.yaml`
(`criteria: [{id, label, lessons}]`), sur le modèle de `title` et `description`.

`feedback` règle ce que `check` montre d'un critère raté, et ce que l'export
porte dans `criteria[].observation` :

| Valeur | `check` montre | `observation` |
| --- | --- | --- |
| `full` | le message complet de l'auteur, exactement comme avant | première ligne, 280 caractères au plus |
| `first-line` | libellé du critère, verdict, et **seulement la première ligne** du message de l'auteur | première ligne, 280 caractères au plus |
| `verdict` | libellé du critère et verdict, aucun message | `null` |

Défaut quand `feedback` est absent : `lab` = `full` ; `challenge` =
`first-line` ; `capstone`, et tout lab qui porte un `exam_passing_score` =
`verdict`. Un critère qui n'a pas pu être évalué (erreur de fixture, erreur de
collecte) s'affiche comme tel, *non évalué : vérification impossible*, jamais
comme non satisfait. Quand le lab n'est plus au catalogue, l'export applique
`verdict`.

**Une épreuve ne donne rien.** Sur un lab en `verdict`, `dsoxlab -v check`
n'affiche pas non plus la sortie brute de pytest : seulement le verdict par
critère, et une ligne qui dit que le détail n'est pas disponible pour une
épreuve. Dans `check --json`, `output` est la chaîne vide et `output_withheld`
vaut `true` ; les compteurs, `failed_checks` et `criteria` (avec une
`observation` à `null`) restent. Sur un lab en `full` ou `first-line`, `-v` et
`output` portent toujours la sortie brute. Le seul moyen d'ouvrir une épreuve
est que son auteur déclare explicitement `feedback: first-line`.

**Un `feedback` déclaré suit le type du lab.** `validate-structure` refuse
`first-line` ou `verdict` sur un `lab`, qui enseigne et montre tout
(`metadata_feedback_lab_guide`), et `full` sur un `challenge` ou un `capstone`,
qui évalue (`metadata_feedback_epreuve_ouverte`). Le moteur applique quand même
la valeur déclarée : c'est un contrôle du catalogue, pas un refus de charger.

**`criteria[].lessons`.** Chaque critère déclaré peut porter `lessons`, une à
cinq URL de leçons du site où le réviser, au format de `doc_url` (`http` ou
`https`, une ancre `#...` est permise). `lab.yaml` porte les URL anglaises,
et `lab.<langue>.yaml` peut donner, par `id` de critère, les URL des mêmes
leçons dans sa langue (0.9.3). `validate-structure` contrôle la forme, refuse
les doublons, une liste vide et plus de cinq entrées, et ne fait aucune requête
réseau. Le moteur ne les **affiche jamais** dans `check` (une épreuve ne donne
rien) et ne les **exporte jamais** : c'est le site qui les lit dans le catalogue
pour dire, après l'envoi d'un résultat, quelles leçons réviser.

### `exam_passing_score`

### `lab_type: validation` — un lab qui défend un guide

Les trois premières formes diffèrent par leur ampleur ; `validation` diffère
par sa **nature**. Ce n'est pas un exercice : c'est une suite d'assertions qui
défend les faits publiés par un guide. Un test rouge y signale un guide à
rafraîchir, pas un apprenant en faute.

Tout ce qui mesure une personne perd donc son objet, et dsoxlab cesse de
l'appliquer :

| Quoi | Sur un lab `validation` |
| --- | --- |
| `check` | **inchangé** — jouer les tests est tout l'objet du lab |
| la note | pas calculée en score, et **rien n'est écrit** dans `<catalogue>/.dsoxlab.db` |
| `scores`, `progress`, `next` | l'ignorent ; `next` ne le propose jamais |
| `hint` | dit qu'il n'y a rien à trouver, au lieu de facturer un indice contre une note qui n'existe pas |
| `validate-structure` | cesse d'exiger que le barème tombe juste, ce qui n'a de sens que pour un exercice noté |
| `run` | **inchangé** — un lab `vm` a toujours besoin de sa machine, un lab `shell` de son répertoire de travail |

La valeur est portée par le **lab**, pas par le dépôt, et c'est délibéré : un
catalogue peut parfaitement porter une stack d'infrastructure et, à côté, deux
suites d'assertions. Un indicateur au niveau du dépôt forcerait une réponse
unique pour l'ensemble.
### `prerequisites` — ce qu'un capstone suppose, et que `doc_url` ne sait pas dire

Un lab porte un seul `doc_url` : la leçon qu'il éprouve. C'est exactement ce
qu'il faut pour un micro-lab — une compétence, une leçon, un jumelage
vérifiable.

Un **capstone** n'entre pas dans ce moule. Il croise plusieurs sujets et ne
peut en nommer qu'un : le champ est honnêtement renseigné, et il
**sous-annonce quand même ce que le lab couvre**. Un lecteur conclut que le
capstone CKA porte sur le dépannage, alors qu'il exige aussi de corriger une
réserve CPU, d'apparier un volume et d'exposer un Service.

```yaml
lab_type: capstone
prerequisites:
  - cka-node-affinity
  - cka-pv-pvc-storageclass
  - cka-troubleshoot-networking
```

Une liste de `doc_url` multiples répondrait à moitié : elle dirait « ce lab
éprouve ces sept leçons », ce qui est vrai et peu utile. Les prérequis disent
l'**ordre**, qui est la vraie information : un catalogue peut rendre la
couverture réelle d'un capstone sans qu'un humain la recopie, et un site qui
consomme le catalogue peut le proposer à la fin d'un chapitre au lieu de le
noyer dans une liste.

Chaque identifiant doit nommer un lab du même catalogue, et
`validate-structure` le vérifie : un prérequis qui pointe dans le vide ne casse
aucun test et n'empêche aucun run — il affiche simplement un ordre qui ne mène
nulle part, c'est-à-dire le genre d'erreur qu'un auteur ne découvre jamais. Un
lab qui se nomme lui-même est signalé aussi.

### `transfer_of` : une variante qui éprouve le transfert, avec ses propres résultats

Réussir un lab montre qu'on sait le suivre. Montrer qu'on sait refaire la même
chose ailleurs demande un autre exercice : même capacité, mais le contexte, une
contrainte ou le diagnostic changent. `transfer_of` déclare cette relation, de la
variante vers le lab qu'elle varie :

```yaml
id: reverse-proxy-variante-tls
title: Publier le service derrière TLS, avec un autre backend
lab_type: lab
transfer_of: reverse-proxy-publier-un-service
```

La valeur est l'identifiant d'**un autre lab du même catalogue**. Une variante
est un lab ordinaire (`lab`, `challenge` ou `capstone`) : il n'y a aucun nouveau
`lab_type`, ni note en texte libre, puisque l'objectif se lit dans le titre et la
description de la variante.

`validate-structure` refuse une valeur qui n'est pas un identifiant
(`content_transfer_invalid_id`), une cible qui ne nomme aucun lab du catalogue
(`content_transfer_unknown`), un lab qui se cible lui-même
(`content_transfer_self`), une cible qui est elle-même une variante
(`content_transfer_chain` : une famille est un lab d'origine et ses variantes,
jamais une chaîne), et un lab `validation` d'un côté ou de l'autre
(`content_transfer_validation`).

Le moteur ne décide rien d'autre. Une variante garde **son propre identifiant et
ses propres résultats** : la base, l'export, le push et le score sont inchangés,
et la relation ne transforme jamais un lab guidé en preuve. La lecture de la
relation revient au site qui consomme le catalogue : `dsoxlab show <lab> --json`
et `dsoxlab list-labs --json` l'exposent sous `transfer_of` (`null` si absent), et
`show` affiche « Variante de transfert de : <id> ».

Un `lab_type: capstone` est un examen blanc, et un examen sans seuil de
réussite n'en est pas un. Déclare la barre, et dsoxlab rend un verdict :

```yaml
lab_type: capstone
exam_passing_score: 70   # pour cent du barème du lab
```

| Où | Ce que ça donne |
| --- | --- |
| `dsoxlab show` | Le seuil, avant que l'apprenant ne commence. |
| `dsoxlab submit` | « Examen réussi » ou « Examen échoué », avec le pourcentage et la barre. |
| `dsoxlab scores` | Une colonne **Verdict**, sur les catalogues qui portent au moins un examen. |

C'est un **pourcentage**, pas un nombre de points. Le barème d'un lab est celui
des `points` de son `challenge/hints.yaml` (100 par défaut, mais libre) : un
seuil absolu voudrait donc dire autre chose d'un lab à l'autre.

La comparaison est exacte : `score × 100 ≥ seuil × barème`. Une copie qui vaut
69,5 % du barème échoue à une barre de 70 %. Un seuil d'examen ne s'arrondit
pas en faveur du candidat.

Absent, ou à `0`, le lab n'est pas un examen et aucun verdict n'est jamais
rendu — c'est le cas de tout lab qui n'est ni un capstone ni un drill.
`dsoxlab validate-structure` refuse une valeur hors de `1..100`.

### `status` : un lab brouillon, poussé mais pas proposé (0.9.3)

Un lab en cours peut vivre sur la branche par défaut sans être montré aux
apprenants. Il le déclare :

```yaml
status: draft     # published (défaut) | draft
```

Sans le champ, le lab est `published` : aucun catalogue existant ne change. Ce
que `draft` change, commande par commande :

| Commande | Sur un lab `draft` |
| --- | --- |
| `list-labs` | Pas listé. `list-labs --drafts` le liste, marqué « brouillon ». `--json` porte `status` pour chaque lab. |
| `next`, `start` sans identifiant | Jamais proposé, jamais compté comme restant. |
| `course` | Refusé, sauf `course <id> --drafts` : c'est ainsi que son auteur le relit. |
| `progress` | Pas compté, ni dans le tableau ni dans `--json`. |
| `export`, `push` | Ses tentatives sont écartées. `export --lab <id>` le refuse, comme un lab `validation`. Les tentatives restent dans la base locale. |
| `run`, `check`, `submit`, `show` | Fonctionnent comme d'habitude quand le lab est nommé par son identifiant, avec une ligne qui dit que c'est un brouillon (sur stderr sous `--json`). |
| `scores` | Inchangé : c'est l'historique local de ce qui a été joué sur cette machine, et rien n'en sort. |
| `validate-structure` | Le valide comme tout autre lab. |

Une valeur inconnue suit la politique de `feedback` : le parseur la garde,
`validate-structure` la signale (`metadata`), et le lab se comporte comme
`published`. Une faute de frappe sur `draft` publie donc le lab, et la CI du
catalogue le dit.

Un **catalogue** peut aussi être en brouillon, dans le manifeste packagé avec
dsoxlab (`src/dsoxlab/templates/catalogues.yml`) : une entrée `draft: true`
n'est proposée ni par `catalog list` (sauf `--drafts`) ni par l'accueil, et
`catalog add <url>` ou `catalog add <id>` l'installe toujours. La table du
README l'écarte, et `scripts/gen-catalogues.py` refuse une entrée **sans**
`draft` qui ne publie aucun lab.

### `runtime`

| Champ | Obligatoire | Type | Défaut | Remarques |
| --- | --- | --- | --- | --- |
| `type` | non | énuméré | `shell` | `shell`, `vm`, et les alias de rétro-compatibilité `kvm` et `incus`. Écrire `vm` dans les nouveaux labs. |
| `targets` | pour `vm` | liste de mappings | `[]` | Ne doit pas être vide pour `vm`. |
| `default` | non | chaîne | | Doit correspondre à un `targets[].name`. |
| `snapshot_required` | non | booléen | `false` | Engage l'outil, ne l'informe pas. Voir plus bas. |
| `session` | non | énuméré | `target` | `target` : session SSH sur l'hôte. `local` : sous-shell local. N'a de sens que pour `vm`. |
| `workdir` | pour `shell` | chaîne | `challenge/work` | Ne doit pas être vide pour `shell`. Ignoré pour `vm`. |
| `fixtures` | non | liste de chaînes | `[]` | Chemins relatifs à `<lab>/fixtures/`, préservés sous `workdir`. |
| `services` | non | liste de mappings | `[]` | Conteneurs dont le lab a besoin le temps de l'exercice. |
| `topology` | non | chaîne | `local` | **Déprécié.** Plus rien ne le lit. |

Une fixture **non déclarée** n'est **pas copiée**, même présente dans
`fixtures/`. Un chemin absolu, ou qui contient `..`, est refusé : une fixture
n'écrit jamais hors du workdir.

#### `runtime.snapshot_required`

Ce champ **engage l'outil**. Déclarer `true` change trois commandes :

| Commande | Avec `snapshot_required: true` |
| --- | --- |
| `run` | Prend un point de reprise **avant** le `setup.yaml`, et **échoue** s'il n'y arrive pas. Le lab ne démarre pas sans le filet qu'il réclame. |
| `reset` | Ramène la machine au point de reprise au lieu de rejouer le `cleanup.yaml`, puis rejoue le `setup.yaml`. |
| `clean` | Retire le point de reprise, et avec lui le fichier de recouvrement qu'il avait créé. |

Un lab qui se passe de filet déclare `false`, ce qui est le défaut et ce que
déclarent aujourd'hui tous les labs de tous les catalogues.

**Ce qu'un point de reprise dsoxlab capture, et ce qu'il ne capture pas.** Sur
le provider `kvm`, c'est un **snapshot externe de disque** (`virsh
snapshot-create-as --disk-only --atomic`), jamais un snapshot interne : le
template Terraform packagé démarre ses machines en UEFI, et libvirt refuse les
snapshots internes sur un firmware pflash. Trois conséquences, écrites ici
plutôt que laissées à découvrir :

- **le disque est capturé, la mémoire ne l'est pas.** Le retour arrière
  redémarre la machine depuis un état disque cohérent, il ne la replace pas
  dans la seconde d'avant. Pour un lab c'est le bon compromis, mais un lab dont
  l'exercice repose sur un processus en cours doit le relancer, pas l'attendre ;
- **un point de reprise crée un fichier de recouvrement** à côté du disque.
  `clean` et `destroy` le retirent, rien d'autre : un lab qui prend un point de
  reprise et n'est jamais nettoyé en laisse un jusqu'à la destruction de
  l'infrastructure ;
- **revenir en arrière n'est pas un `virsh snapshot-revert`.** dsoxlab arrête la
  machine, vide le recouvrement et la redémarre. Le point de reprise survit,
  donc il resert ; mais il doit rester la couche du dessus du disque, et dsoxlab
  refuse le retour arrière quand ce n'est plus le cas, plutôt que de jeter le
  mauvais fichier.

#### `runtime.targets[]`

| Champ | Obligatoire | Type | Remarques |
| --- | --- | --- | --- |
| `name` | **oui** | chaîne | Identifiant court de la CLI, passé à `--target`. |
| `host` | **oui** | chaîne | FQDN, doit figurer dans `meta.yml` `infra.hosts[].name`. |
| `label_en` | non | chaîne | |
| `label_fr` | non | chaîne | |
| `roles` | non | mapping | Hôtes additionnels par rôle. Chaque rôle devient le groupe Ansible `lab_<role>`. |

#### `runtime.services[]`

Quelle commande fait quoi de ces conteneurs, et c'est le moteur qui le décide,
jamais le lab :

| Commande | Ce qu'elle fait des services |
| --- | --- |
| `run`, `check` | les **démarrent** (un conteneur déjà debout est réutilisé), attendent `ready_tcp` **et** `ready_exec`, puis rejouent `post_start` |
| `reset` | les **arrête puis les recrée**, avant de rejouer la préparation : un lab remis à zéro repart du même état qu'un premier `run`, services compris |
| `clean` | les **arrête** |

`reset` ne les touchait pas jusqu'à la 0.8.1, alors qu'il se décrit comme
« clean + start » : sur un lab à services, on repartait donc d'une base de
données peuplée au tour précédent, et l'état de départ n'était pas reproductible.

| Champ | Obligatoire | Type | Défaut | Remarques |
| --- | --- | --- | --- | --- |
| `name` | **oui** | chaîne | | Unique dans le lab. C'est aussi le **nom d'hôte** sous lequel les autres services le joignent. |
| `image` | **oui** | chaîne | | Image, tag compris. dsoxlab lance exactement ce que tu déclares. |
| `ports` | non | liste de chaînes | `[]` | Publications Docker `-p`, `hôte:conteneur`. |
| `run_args` | non | liste de chaînes | `[]` | Arguments bruts ajoutés au `docker run`. |
| `env` | non | mapping | `{}` | `-e NOM=valeur`. |
| `ready_tcp` | non | entier | `0` | Port **de l'hôte** à sonder. Sur un port publié, il ment à lui seul : le proxy Docker accepte avant que le service écoute. |
| `ready_exec` | non | chaîne ou argv | `[]` | Sonde jouée **dans** le conteneur, réessayée jusqu'au succès. Le seul signal de disponibilité fiable. |
| `ready_timeout` | non | entier | `90` | Secondes, pour les deux sondes. |
| `post_start` | non | liste de chaînes ou d'argv | `[]` | Commandes jouées dans le conteneur une fois prêt. **Rejouées à chaque démarrage**, elles doivent donc être idempotentes. |
| `spawns` | non | liste de chaînes | `[]` | Fragments de nom des conteneurs que ce service lance **lui-même**, quand on lui confie le socket Docker. Chacun part tel quel dans `docker ps --filter name=`, donc une sous-chaîne et non un glob. dsoxlab les retire quand il (re)crée le conteneur du service et à `clean`, jamais quand il réutilise un conteneur debout : ce que le service a engendré depuis est alors le travail en cours de l'apprenant. Les conteneurs nommés `dsoxlab-…` sont toujours épargnés. Un fragment de nom reste un fragment de nom : deux instances du même produit lancées en parallèle, sur deux projets, se marcheront dessus. |

### `validation`

| Champ | Obligatoire | Type | Défaut |
| --- | --- | --- | --- |
| `functional` | non | booléen | `true` |
| `security` | non | booléen | `false` |
| `persistence_after_reboot` | non | booléen | `false` |

Purement déclaratif. dsoxlab ne lit jamais ce bloc pour décider quoi que ce
soit : ce sont les tests qui prouvent.

### `lab.<langue>.yaml`

Un `lab.fr.yaml` posé à côté de `lab.yaml` surcharge `title`, `description`,
`doc_url`, ainsi que le `label` et les `lessons` de chaque critère (appariés par
`id`) pour cette langue, **et rien d'autre**. Toute autre clé y est ignorée, et
`validate-structure` le dit. Un `id` y est toléré sans être lu : il nomme le
lab pour qui ouvre le fichier.

`lab.yaml` porte les valeurs anglaises, l'anglais étant la langue par défaut de
l'outil. Une leçon existe dans chaque langue du site à une URL qui ne se déduit
pas de l'autre, d'où `doc_url` et `lessons` dans la traduction (0.9.3) :
`guide`, `show` et `list-labs --json` rendent l'URL de la langue de la session.
`validate-structure` contrôle la forme de chaque URL qu'une traduction
substitue, et `--check-urls` l'interroge.

---

## Valeurs énumérées de la v1

| Champ | Valeurs |
| --- | --- |
| `lab_type` | `lab`, `challenge`, `capstone`, `validation` |
| `status` | `published`, `draft` |
| `runtime.type` | `shell`, `vm`, `kvm`, `incus` |
| `runtime.session` | `target`, `local` |
| `schema_version` | `1` |

Tout le reste est libre à dessein : `level`, `difficulty`, `section`, `skills`,
`distros`, `track`, `certification_tags` et `repo.category` appartiennent au
catalogue, pas au moteur. Une liste fermée y ferait connaître un domaine
technique à dsoxlab, ce qu'il ne doit pas.

---

## Ce que la v1 garantit, et ce qui la casserait

**Stable.** Chaque champ ci-dessus garde son nom, son type et son sens pendant
toute la vie de la v1. Un fichier valide en v1 reste lisible par tout dsoxlab
qui déclare lire la v1.

**Permis sans changer de version :**

- ajouter un champ **optionnel**. Un dsoxlab plus ancien l'ignore, ce qu'il
  faisait déjà de toute clé inconnue ;
- ajouter une valeur à un énuméré, quand l'employer reste optionnel ;
- relâcher une contrainte (un champ qui devient optionnel).

**Exige une version 2 :**

- retirer un champ, ou le renommer ;
- rendre obligatoire un champ optionnel ;
- changer le type ou le sens d'un champ existant ;
- retirer une valeur d'un énuméré ;
- changer un défaut.

Les clés inconnues sont **ignorées par le parseur**, **refusées par les schémas
JSON** (`additionalProperties: false`) et **signalées par `dsoxlab
validate-structure`**. La combinaison est voulue, et chaque pièce répond à un
besoin différent :

- le **moteur** reste tolérant, pour qu'un outil v1 survive à un catalogue
  v1.1. Cela ne changera pas : c'est ce qui fait tenir le versionnement ;
- ton **éditeur** souligne `skils:` pendant que tu l'écris ;
- `validate-structure` échoue dessus, parce que toléré n'est pas voulu. Quatre
  clés écrites de bonne foi vivaient dans les catalogues réels sans que
  personne ne les lise, dont un `exam_passing_score` dans onze labs d'examen :
  leur auteur croyait poser un seuil de réussite, et rien ne le posait. À la
  racine d'un `lab.yaml`, une clé inconnue est une faute de frappe ou une
  attente déçue, presque jamais une extension délibérée.

Le contrôle porte sur `meta.yml`, `lab.yaml` et leurs fichiers de traduction,
et il descend dans chaque bloc que le contrat décrit. Il ne descend **pas**
dans les mappings libres — `runtime.targets[].roles`,
`runtime.services[].env`, `infra.providers.<provider>` — dont les clés
appartiennent au catalogue.

Si un schéma ou `validate-structure` signale une clé à laquelle tu crois, c'est
que cette clé n'est pas dans le contrat : vérifie sur cette page.

---

## Chemin de migration vers une future v2

Il n'en existe aucune aujourd'hui : `1` est la seule version que dsoxlab lit, et
aucun catalogue ne déclare le champ. Voici le chemin qu'elle prendra, énoncé
maintenant pour ne pas être improvisé plus tard.

1. **Une v2 s'annonce dans le CHANGELOG**, avec la liste exacte de ce qui
   change, avant que le moindre outil ne l'impose.
2. **L'outil apprend la v2 avant que les catalogues s'en servent.** Un dsoxlab
   qui lit la v2 continue de lire les fichiers v1 tels quels. Les deux versions
   cohabitent pendant au moins une version mineure.
3. **On met l'outil à jour d'abord**, le catalogue ensuite :
   `uv tool upgrade dsoxlab`. Cet ordre n'est pas une préférence. Un fichier v2
   lu par un outil v1 est écarté ; un fichier v1 lu par un outil v2 fonctionne
   toujours.
4. **On migre fichier par fichier.** `schema_version` vaut par fichier, pas par
   dépôt : un catalogue peut porter des labs v1 et v2 à la fois. C'est
   exactement pourquoi un lab illisible est écarté plutôt que fatal : sans cela,
   personne ne pourrait jamais publier le premier lab v2 sans casser le
   catalogue de tous les apprenants pas encore à jour.
5. **`dsoxlab validate-structure` est la commande qui aide.** Elle lit
   `schema_version` sur le disque, avant la découverte, et rapporte donc en une
   passe tous les fichiers en retard ou en avance, y compris ceux qu'aucun autre
   contrôle ne peut voir.

---

## Se servir des schémas

### Dans ton éditeur

Pose cette ligne en tête du fichier. L'extension YAML de VS Code, et tout
éditeur qui fait tourner `yaml-language-server`, complètent alors les champs et
soulignent les fautes à la frappe.

Dans `lab.yaml` :

```yaml
# yaml-language-server: $schema=https://raw.githubusercontent.com/stephrobert/dsoxlab/main/schemas/lab.schema.json
id: mon-lab
title: Mon lab
```

Dans `meta.yml` :

```yaml
# yaml-language-server: $schema=https://raw.githubusercontent.com/stephrobert/dsoxlab/main/schemas/meta.schema.json
repo:
  id: ma-formation
  category: mon-domaine
```

C'est un commentaire YAML : dsoxlab l'ignore, comme tout outil qui ne le
cherche pas.

### En CI, sans installer dsoxlab

Les URL sont de simples fichiers, que n'importe quel validateur JSON Schema sait
récupérer. C'est tout l'intérêt de les publier : un dépôt de catalogue peut
vérifier son propre YAML sans dépendre de l'outil Python.

### Quelle URL employer

Deux formes, qui répondent à deux questions différentes.

| Forme | URL | À employer quand |
| --- | --- | --- |
| Mouvante | `https://raw.githubusercontent.com/stephrobert/dsoxlab/main/schemas/lab.schema.json` | Tu écris un catalogue et tu veux que le schéma suive le contrat au fil de ses évolutions. C'est le `$id` du schéma lui-même. |
| Épinglée | `https://raw.githubusercontent.com/stephrobert/dsoxlab/v0.1.46/schemas/lab.schema.json` | Tu es en CI et tu veux un résultat qui ne bouge pas sous tes pieds. Remplace `v0.1.46` par la version que tu vises. |

**Pourquoi `raw.githubusercontent.com` plutôt qu'un domaine à nous.** Une URL de
schéma n'a qu'un métier : résoudre, pour toujours, vers exactement les octets
vers lesquels elle résolvait hier. Un tag sur un dépôt public fait cela sans
aucune infrastructure à tenir, sans certificat à renouveler et sans redirection
à oublier, et il est versionné par la release elle-même : le tag qui porte le
code porte le schéma qui le décrit. Un domaine dédié ajouterait un service à
maintenir en vie pour un fichier qui ne change pas, et un service qui meurt
emporte l'éditeur de tous les auteurs. Le prix est une URL que personne ne
trouvera jolie, et une dépendance à GitHub, que le dépôt a déjà.

**Pourquoi `$id` pointe vers `main` et non vers un tag.** `$id` est l'identité
du schéma, pas celle d'une release. Le réestampiller à chaque tag donnerait au
même schéma une identité différente dans chaque version, ce que `$id` existe
justement pour éviter. L'épinglage a sa place dans la ligne que tu écris dans
ton fichier, où tu peux la choisir ; l'identité a la sienne dans le schéma, où
tu ne le peux pas.
