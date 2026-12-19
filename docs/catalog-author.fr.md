# dsoxlab pour l'auteur de catalogue

**Public :** vous écrivez des labs, dans votre propre dépôt. Vous voulez savoir
ce que dsoxlab lit, ce qu'il refuse, et où il vous ignorera en silence.

**Langue :** [English](./catalog-author.md) · [Français](./catalog-author.fr.md)

La référence champ par champ est [le contrat v1](./contract-v1.fr.md). Cette
page est le mode d'emploi autour : comment un catalogue est agencé, dans quel
ordre le contrôler, et quels pièges coûtent le plus de temps.

---

## Ce qu'est un catalogue

Un dépôt avec un `meta.yml` à la racine et un `lab.yaml` par lab sous `labs/`.
Rien d'autre ne le lie à dsoxlab : aucune dépendance à installer, aucun plugin à
écrire. Retirer dsoxlab doit laisser les labs jouables à la main
(`ansible-playbook setup.yaml` puis `pytest`) : c'est le test de non-couplage, et
c'est lui qui garde le moteur neutre vis-à-vis du domaine.

```text
ma-formation/
├── meta.yml                    ← catalogue : identité, topologie, ordre des sections
├── meta.fr.yml                 ← optionnel : titres et descriptions en français
├── ssh/id_ed25519.pub          ← produite par instructor bootstrap, jamais commitée
└── labs/
    └── mon-domaine/l1/premier-lab/
        ├── lab.yaml            ← obligatoire
        ├── README.md           ← obligatoire
        ├── setup.yaml          ← obligatoire pour runtime vm, optionnel pour shell (Ansible)
        ├── cleanup.yaml        ← obligatoire pour runtime vm, optionnel pour shell (Ansible)
        ├── fixtures/           ← optionnel, pour runtime shell
        └── challenge/
            ├── README.md       ← obligatoire : la mission affichée par `dsoxlab challenge`
            ├── hints.yaml      ← optionnel : les indices et leur coût
            └── tests/
                └── test_functional.py   ← obligatoire, nom exact
```

`challenge/tests/test_functional.py` est le seul nom de fichier de test que le
validator exige. Rien n'interdit d'en poser d'autres à côté : pytest collecte le
répertoire.

---

## Ce que contient chaque fichier

Deux fichiers Markdown, et le moteur lit chacun à un moment différent :

| Fichier | Lu par | Contient |
| --- | --- | --- |
| `README.md` | `dsoxlab course`, découpé par un `course.yaml` ou par ses propres titres | le cours : ce que le lab enseigne, et ce qu'il suppose connu |
| `challenge/README.md` | `dsoxlab challenge` ; affiché par `run` avant l'ouverture de la session SSH d'un lab `vm`, l'hôte n'ayant pas dsoxlab ; lu par `validate-structure` pour le barème | l'énoncé : la situation (où se trouve l'apprenant et ce qui ne va pas, pas les gestes qui le corrigent), puis la mission, sous forme de tâches notées, et la façon de la valider |

Les deux sont exigés par le validator de structure, en anglais et en français
(`README.fr.md`, `challenge/README.fr.md`). **`scenario.md` ne fait plus partie
d'un lab** (0.9.9) : il portait la situation à côté d'un énoncé qui portait la
mission, deux fichiers pour un même propos, et le validator le refuse
désormais. Son contenu va en tête de `challenge/README.md`. `dsoxlab new lab`
écrit les deux fichiers, avec `lab.yaml`, `test_functional.py` et, pour un lab
`vm`, `setup.yaml` et `cleanup.yaml`.

**Le barème.** dsoxlab note **par test** : cinq `def test_` dans
`test_functional.py`, c'est vingt points chacun, les indices déduits ensuite.
La mission annonce ce barème, et `validate-structure` tient les deux ensemble —
ajouter un test à un lab décale silencieusement tout son barème, et ce contrôle
est la seule chose qui s'en aperçoit :

```markdown
5 tâches, 100 points, 20 minutes

### Tâche 1 — Créer le groupe (20 pts)
```

Un titre `### ` portant `(N pts)` ou `(N points)` est une tâche notée ; une
ligne annonçant *N tâches* et *M points* est l'annonce. Les titres `##` ne sont
pas comptés, si bien qu'un examen blanc peut grouper ses tâches en sections
sans doubler son propre total. Le validator échoue quand les tâches ne
totalisent pas le barème annoncé (`content_scoring_points_mismatch`), quand
leur nombre diffère de celui annoncé (`content_scoring_count_mismatch`), ou du
nombre de tests (`content_scoring_tasks_vs_tests`). Une mission qui n'annonce
aucun point par tâche n'est pas contrôlée du tout : un examen blanc qui vérifie
plusieurs choses par tâche a fait un autre choix, tout aussi valable.
`challenge/README.fr.md` est lu en premier lorsqu'il existe.

**Les indices.** `challenge/hints.yaml` porte le barème et les indices, dans
l'ordre où ils seront donnés :

```yaml
points: 100            # le barème du lab ; 100 quand le fichier est absent
hints:
  - text_en: "The group must exist before the user does."
    text_fr: "Le groupe doit exister avant l'utilisateur."
    cost: 10           # points retirés quand l'apprenant le prend (défaut 10)
```

Une clé unique `text`, héritée, est encore lue, et une valeur en base64 est
décodée pour qu'un indice ne ressorte pas dans un `git grep` ; ni l'une ni
l'autre n'est nécessaire dans un lab neuf.

**Les tests.** pytest s'exécute depuis la **racine du catalogue**, donc un
`conftest.py` posé là est collecté pour tous les labs : c'est là que va
l'import de `build_inventory` décrit plus bas, et là qu'un catalogue de labs
`shell` résout `<lab>/challenge/work` depuis l'emplacement du fichier de test.
`dsoxlab new catalog` en écrit un qui porte l'aide `message(en=…, fr=…)` et une
fixture `host`, et à dessein aucun `from dsoxlab… import` en tête : les tests
d'un lab doivent rester jouables par un simple `pytest`. Pour un lab `vm`,
`host` est la machine que nomme `DSOXLAB_TARGET_HOST`, ou la cible par défaut du
`lab.yaml` ; pour un lab `shell`, le poste local. Elle remplace la fixture `host`
de testinfra, qui vise le poste local quand aucun hôte n'est donné. Les
catalogues créés avant la 0.11.2 ne l'ont pas : copiez-la depuis un catalogue
neuf, ou écrivez la vôtre.


## `validate-structure` voit les labs qu'il ne peut pas charger

Depuis la 0.1.97, cette page ne dit plus de lancer `list-labs` d'abord. Ce conseil
existait parce que le validator itérait sur les labs **découverts avec succès** :
un `lab.yaml` qui levait au parsing n'y était tout simplement pas, si bien que le
validator validait les survivants et ne disait rien du disparu. On pouvait lire
« ✔ tous les labs sont valides » sur un catalogue amputé d'un lab.

Il rapporte désormais les deux moitiés de cet angle mort, sous **Labs que le
moteur ne voit pas**, et il échoue :

- un `lab.yaml` **présent sur le disque que le moteur ne sait pas charger** — YAML
  cassé, champ requis manquant — avec la cause et la ligne où regarder ;
- un lab **déclaré dans `meta.yml: sections[].labs[]` sans `lab.yaml` à cet
  emplacement**. La découverte se fait par chemin : une telle entrée ne
  correspondait à rien, et personne n'était prévenu qu'on l'attendait.

Un `schema_version` que cet outil ne sait pas lire garde son propre message, qui
dit que la réparation est un dsoxlab plus récent, et non une retouche de votre
fichier.

Le message complet du parseur va toujours dans
`~/.local/state/dsoxlab/dsoxlab.log`, que `dsoxlab support` collecte : le rapport,
lui, garde la première ligne et la position, parce que six lignes de prose PyYAML
dans un rapport cachent toutes les autres anomalies.

---

## Préparer le terrain d'un lab shell

Un lab `shell` est déclaratif : un répertoire de travail et des fixtures. Une
épreuve a parfois besoin de plus avant que l'apprenant commence, des machines
déjà en service, un stockage partagé, une **panne tirée au hasard** qu'il ne
doit pas lire dans ses fichiers. Elle peut alors porter, à la racine du lab, les
mêmes playbooks qu'un lab `vm` (issue #298) :

| Fichier | Joué par | Sur |
| --- | --- | --- |
| `setup.yaml` | `run`, après la copie des fixtures ; `reset`, en second | `localhost`, connexion locale |
| `cleanup.yaml` | `clean`, **avant** d'effacer le répertoire de travail ; `reset`, en premier | `localhost`, connexion locale |

Les deux sont **optionnels** : un lab `shell` qui n'en porte pas se comporte
exactement comme avant. Un playbook en échec fait sortir `run` en **2**, sans
ouvrir de session sur un terrain à moitié préparé.

Les playbooks reçoivent trois variables : `lab_id`, `lab_workdir` (le
répertoire de travail de l'apprenant) et `lab_state_dir`, le répertoire d'état
du lab, **hors** du répertoire de travail. La préparation y range ce que les
tests doivent connaître sans le mettre sous les yeux de l'apprenant : l'incident
tiré, les identifiants de référence. `check` l'exporte aux tests sous
`LAB_STATE_DIR`. Ce n'est pas un secret, la machine est celle de l'apprenant :
c'est une séparation, comme les tests eux-mêmes.

On reste dans le déclaratif : un playbook, jamais un script. Le refus de
`runtime/kvm.sh` et `runtime/incus.sh` tient toujours.

---

## Ce que `validate-structure` vérifie

Trois familles, toutes locales et hors ligne par défaut.

**Structure.** `lab.yaml`, `README.md`, `challenge/README.md`, `challenge/tests/` et
`challenge/tests/test_functional.py`. Un lab `vm` exige en plus `setup.yaml` et
`cleanup.yaml`, un `runtime.targets[]` non vide, et un `runtime.default` qui
corresponde à l'une de ces cibles. Un lab `shell` exige un `runtime.workdir` non
vide.

**Métadonnées.** `id`, `title`, `level` et `doc_url` non vides, `skills` et
`distros` non vides, `doc_url` en `http(s)`, `lab_type` parmi
`lab | challenge | capstone | validation`, et `exam_passing_score` entre 1 et
100 quand il est déclaré.

**`exam_blocking_checks` : l'exigence qu'aucun total ne compense.** Une épreuve
annonce souvent un fait critique, perdre la donnée, laisser fuiter le secret,
couper l'accès, et promet qu'aucune moyenne ne le rachète. Déclarez les noms
des fonctions de test correspondantes, et le moteur tient la promesse : un
échec sur l'un d'eux refuse l'épreuve quel que soit le score, et `submit` le
dit en nommant le contrôle.

```yaml
lab_type: challenge
exam_passing_score: 75
exam_blocking_checks:
  - test_la_donnee_de_l_application_est_intacte
```

Sans ce champ, la promesse était écrite et le moteur disait le contraire :
quatre contrôles sur cinq donnent 80, et 80 passe un seuil de 75. Le champ
n'est accepté que sur un `lab_type` qui évalue, et chaque nom doit correspondre
à une fonction de `challenge/tests/test_functional.py` : un test renommé
désarmerait l'exigence en silence, donc `validate-structure` le refuse.

**`feedback` : ce que montre un contrôle raté dépend de ce que le lab est.**
Un lab guidé enseigne : il montre le message entier, `feedback: full`. Un
challenge ou une épreuve évalue : il montre la première ligne
(`first-line`) ou le seul verdict (`verdict`), sinon le message donnerait la
réponse. Le moteur applique déjà cette règle quand `feedback` est absent, et
c'est le plus simple : ne déclarez la clé que pour choisir `verdict` sur un
challenge. `validate-structure` refuse une valeur déclarée qui contredit la
règle, `first-line` ou `verdict` sur un `lab`, `full` sur un `challenge` ou un
`capstone`.

Un mot sur la dernière valeur, parce qu'elle change ce que fait dsoxlab et non
l'ampleur du lab : un lab `validation` n'est **pas un exercice**. C'est une
suite d'assertions qui défend un guide publié, donc il n'inscrit aucune note,
ne prend aucune place dans la progression et n'offre pas d'indice — `check`
seul est sa raison d'être. Le barème n'est pas contrôlé non plus, puisqu'il n'y
a personne à noter. Voir
[le contrat](./contract-v1.fr.md#lab_type-validation--un-lab-qui-défend-un-guide).

**Contenu.** Tout lien relatif d'un Markdown du lab pointe sur un fichier
existant ; le barème annoncé correspond à la note réellement calculée ; un
document traduit d'un seul côté est signalé ; `runtime.targets[].host` et les
`roles` existent dans les hôtes du `meta.yml` ; et aucun fichier d'un répertoire
`solution/` n'est lisible en clair (un catalogue sans `solution/` n'est pas en
faute, il a fait un autre choix).

`--check-urls` ajoute le seul contrôle réseau. Chaque `doc_url` distincte est
demandée une fois : un `404` est un défaut du lab et fait échouer la commande ;
une URL à laquelle le réseau n'a pas répondu, après trois essais, est rapportée à
part (`doc_urls_unreachable` en `--json`) et ne la fait **pas** échouer, puisqu'un
contrôle qui n'a pas pu regarder ne conclut rien.

Le contrôle suit les règles de consultation du site. Il n'envoie que des `HEAD`,
avec le user-agent `dsoxlab-doc-url-check/<version>
(+https://www.stephane-robert.info/docs/dsoxlab/)` et un identifiant
`X-Dsoxlab-Run` par exécution. Il envoie 5 requêtes par seconde au plus, une à la
fois, et vérifie 150 URL distinctes au plus par exécution. Un `405` déclenche un
seul `GET`, qui est signalé. Un `403`, ou un `202` qui porte
`x-amzn-waf-action: challenge`, veut dire que la protection du site a bloqué la
requête : c'est dit tel quel, jamais comme un lien cassé, et jamais réessayé. Un
`429` respecte `Retry-After`, puis attend un peu plus à chaque fois, trois
tentatives au plus. Ces cas sont listés avec les URL injoignables et ne font pas
échouer la commande.

### Chaque clé, et ce qu'elle veut dire

Le validateur nomme chaque anomalie par une clé stable. Un test tient cette table
en phase avec le code : ajouter un contrôle sans le documenter ici fait échouer
la suite.

| Clé | Ce que ça veut dire |
| --- | --- |
| `struct_missing_file` | un fichier requis est absent |
| `struct_missing_dir` | `challenge/tests/` est absent |
| `struct_vm_targets_empty` | un lab `vm` ne déclare aucune `runtime.targets` |
| `struct_default_unknown` | `runtime.default` nomme une target que `targets[]` ne définit pas |
| `struct_shell_workdir_empty` | un lab `shell` ne déclare pas de `runtime.workdir` |
| `struct_session_unknown` | `runtime.session` n'est ni `target` ni `local` |
| `metadata_field_empty` | un champ requis est vide |
| `metadata_list_empty` | `skills` ou `distros` est une liste vide |
| `metadata_doc_url_scheme` | `doc_url` n'est pas en http(s) |
| `metadata_lab_type_invalid` | `lab_type` sort de l'énuméré |
| `metadata_exam_score_invalid` | `exam_passing_score` est hors bornes |
| `metadata_exam_score_sans_epreuve` | `exam_passing_score` est déclaré sur un `lab_type` qui n'évalue pas : seuls `challenge` et `capstone` le font |
| `metadata_blocking_check_inconnu` | `exam_blocking_checks` nomme un test absent de `challenge/tests/test_functional.py` : un test renommé désarmerait l'exigence en silence |
| `metadata_blocking_sans_epreuve` | `exam_blocking_checks` est déclaré sur un `lab_type` qui ne note personne : seuls `challenge` et `capstone` évaluent |
| `metadata_feedback_inconnu` | `feedback` sort de `full`, `first-line`, `verdict` : le moteur applique à la place le défaut du type de lab |
| `metadata_feedback_lab_guide` | un `lab` guidé déclare `feedback: first-line` ou `verdict` : il cacherait le message qui enseigne |
| `metadata_feedback_epreuve_ouverte` | un `challenge` ou un `capstone` déclare `feedback: full` : le message entier donnerait la réponse |
| `metadata_critere_id_invalide` | un `criteria[].id` ne respecte pas `[\w.:\[\]-]{1,128}` |
| `metadata_critere_id_double` | deux critères déclarent le même `id` |
| `metadata_critere_sans_test` | un critère ne liste aucun test : il ne serait jamais évalué |
| `metadata_critere_test_inconnu` | un critère nomme une fonction de test qui n'existe nulle part dans `challenge/tests/` : un test renommé viderait le critère en silence |
| `metadata_critere_test_partage` | un test appartient à plusieurs critères |
| `metadata_lecons_vide` | un critère déclare une liste `lessons` vide |
| `metadata_lecons_trop` | un critère liste plus de cinq leçons |
| `metadata_lecon_url_invalide` | une leçon n'est pas une URL `http(s)` |
| `metadata_lecon_doublon` | un critère liste deux fois la même leçon |
| `content_broken_links` | un lien relatif ne pointe sur rien |
| `content_missing_english` | un document n'est traduit que d'un côté |
| `content_scoring_points_mismatch` | les tâches totalisent un autre nombre de points que celui annoncé |
| `content_scoring_count_mismatch` | l'en-tête annonce un autre nombre de tâches notées |
| `content_scoring_tasks_vs_tests` | tâches notées et tests ne se correspondent pas |
| `content_target_host_unknown` | l'hôte d'une target est absent de `infra.hosts[]` |
| `content_role_host_unknown` | une entrée de `roles` nomme un hôte inconnu |
| `content_prerequisite_unknown` | une entrée de `prerequisites` ne nomme aucun lab de ce catalogue |
| `content_prerequisite_self` | un lab se déclare son propre prérequis |
| `content_transfer_invalid_id` | `transfer_of` n'est pas un identifiant de lab |
| `content_transfer_unknown` | `transfer_of` ne nomme aucun lab de ce catalogue |
| `content_transfer_self` | un lab se déclare sa propre origine de transfert |
| `content_transfer_chain` | `transfer_of` vise un lab qui est lui-même une variante : une famille est un lab d'origine et ses variantes |
| `content_transfer_validation` | un lab `validation` entre dans une famille de transfert, comme variante ou comme origine |
| `content_solution_plaintext` | un fichier de `solution/` est lisible en clair |
| `content_fixture_missing` | une fixture est déclarée mais absente de `fixtures/` |
| `content_fixture_undeclared` | un fichier est dans `fixtures/` sans être déclaré |
| `content_fixture_escapes` | un chemin de fixture est absolu ou contient `..` |
| `content_doc_url_no_scheme` | `doc_url` ne porte aucun schéma d'URL |
| `content_doc_url_scheme` | `doc_url` emploie un schéma autre que http(s) |
| `schema_version_too_new` | le fichier déclare un `schema_version` que ce dsoxlab ne sait pas lire |
| `lab_yaml_illisible` | un `lab.yaml` existe sur le disque mais le moteur ne sait pas le charger |
| `lab_yaml_illisible_position` | le même cas, quand le parseur donne une ligne et une colonne |
| `lab_declare_absent` | le `meta.yml` déclare un lab et aucun `lab.yaml` ne s'y trouve |
| `category_absente_avec_labs` | le dépôt porte des labs mais ne déclare pas `repo.category` |
| `portail_refuse` | `learning.portal_url` ne passe pas [la politique du portail](./security.fr.md) — `https`, un hôte, pas d'identifiants, pas de caractère de contrôle |
| `bootstrap_absent` | `infra.bootstrap` nomme un playbook qui n'est pas sur le disque |
| `bootstrap_hors_depot` | `infra.bootstrap` sort du catalogue (chemin absolu, ou `..`) |
| `hote_en_double` | un nom d'hôte apparaît deux fois entre `infra.hosts` et `infra.optional_hosts`, qui partagent les mêmes noms |
| `doc_perimee_list_labs_avant` | un Markdown hors `labs/` dit encore de lancer `list-labs` avant `validate-structure`, ou que le validateur ne voit pas un lab illisible ou absent : faux depuis la 0.1.97 |
| `doc_perimee_status_joignabilite` | un Markdown hors `labs/` présente `dsoxlab status` comme le test de joignabilité des hôtes ; c'est `dsoxlab infra status` |
| `doc_perimee_runtime_host` | un Markdown hors `labs/` dit que chaque `runtime.host` pointe un hôte ; ce champ n'a jamais été lu |
| `doc_perimee_fixtures_a_plat` | un Markdown hors `labs/` dit que les fixtures sont copiées à plat ; elles gardent leur chemin déclaré depuis la 0.1.37 |

**Ce qu'il vérifie et qu'il laissait passer :** un lab listé dans `meta.yml` sans
rien sur le disque, et un `lab.yaml` que le moteur ne sait pas charger. Les deux
étaient muets jusqu'à la 0.1.97 — le validator ne parcourait que ce que la
découverte avait déjà chargé avec succès.

---

## Les pièges

**1. `runtime.type` vaut `vm`, pas `kvm` ni `incus`.** Ces deux valeurs sont des
alias tolérés, traités à l'identique. Le vrai backend vient de
`meta.yml: infra.provider`. Écrivez `vm`.

**2. `runtime.host` n'existe pas.** Aucun code ne le lit, il est donc ignoré en
silence. Le FQDN vit dans `runtime.targets[].host`.

**3. La découverte se fait par chemin, jamais par `id`.** Un lab existe si et
seulement si `labs/**/lab.yaml` existe. Le `meta.yml` ne fait qu'**ordonner** les
labs et **nommer** les blocs ; le rattachement compare le chemin relatif depuis
`labs/` aux entrées `sections[].labs[]`. L'`id` n'est qu'une clé CLI.

**4. Le zéro-bash est imposé.** Le validator **rejette** `cleanup.sh`,
`runtime/kvm.sh`, `runtime/incus.sh`, `runtime/shell.sh` et `Makefile` dans un
répertoire de lab. La préparation est déclarative (`lab.yaml`) ou Ansible
(`setup.yaml`).

**5. `fixtures/` et `runtime.fixtures` doivent dire la même chose.** Le runtime
shell itère sur `runtime.fixtures`, **pas** sur le répertoire `fixtures/` — les
deux peuvent donc diverger, et les deux sens échouaient en silence. Depuis la
0.1.76 pour `run` et la 0.1.84 pour le validator, plus aucun :

| Situation | Ce qui se passe |
| --- | --- |
| déclarée, absente du disque | `run` **échoue** (code 2) et nomme toutes les fautives d'un coup |
| présente sur le disque, non déclarée | `validate-structure` la signale (`content_fixture_undeclared`) |
| chemin qui sort du workdir | signalé, et refusé à l'exécution (`content_fixture_escapes`) |

La validation précède **toute** copie : c'est donc tout ou rien, parce qu'un
répertoire de travail à moitié rempli a l'air de marcher, et que l'apprenant
cherche alors l'erreur dans son propre travail. Ce défaut a rendu **7 labs
injouables le 2026-07-28**, tous marqués faits — il se cachait d'autant mieux
que les outils de vérification des corrigés copient, eux, le répertoire entier :
la solution passait au vert pendant que le parcours apprenant était cassé.

Les fichiers cachés (`.gitkeep`) sont exemptés : ils servent à versionner un
répertoire vide, et les signaler serait un faux positif que chaque auteur
apprendrait à ignorer.

Le chemin déclaré est préservé : `modules/stockage/main.tf` atterrit sous
`<workdir>/modules/stockage/main.tf`, répertoires intermédiaires compris.

**6. Une clé hors contrat est signalée, pas refusée.** Depuis la 0.1.54,
`validate-structure` nomme toute clé que le moteur ne lira jamais, avec la plus
proche qu'il lit vraiment au même niveau. Le parseur reste tolérant à dessein,
c'est une garantie de la v1 : ce contrôle est un lint, pas un refus de charger.

---

## Des tests qui prouvent

Un lab est noté par pytest avec `pytest-testinfra`, et les deux sont embarqués
dans dsoxlab : un catalogue n'installe aucun outillage de test.

Écrivez des assertions sur l'**état du système**, jamais sur les commandes
tapées. Pour un lab `vm`, le `conftest.py` du catalogue construit les hôtes
testinfra depuis l'inventaire que dsoxlab génère :

```python
from dsoxlab.infra.inventory import build_inventory, read_terraform_outputs, write_ssh_config
```

C'est le seul import qu'un catalogue fait de dsoxlab, et il existe pour qu'aucun
lab ne code une adresse IP en dur. L'hôte à inspecter est nommé par
`DSOXLAB_TARGET_HOST`, que `dsoxlab check --target <nom>` pose : sans le lire, un
lab multi-distributions ne teste jamais que son hôte par défaut.

Trois groupes Ansible sont injectés à l'exécution : `labenv` (tous les hôtes du
`meta.yml`, porteur des host_vars), `lab_target` (la cible résolue, celle que les
playbooks d'un lab doivent viser) et un `lab_<role>` par entrée de `roles`.

---

## Traductions

| Fichier | Surcharge |
| --- | --- |
| `lab.fr.yaml` | `title`, `description` et `doc_url` de ce lab, le `label` et les `lessons` de ses critères, et rien d'autre |
| `meta.fr.yml` | `repo.title`, `repo.description`, `sections[].title` et `sections[].description`, appariés **par `id`** |
| `course.fr.yaml` | Les titres de sections du cours |

Les fichiers de base portent l'anglais, puisque l'anglais est la langue par
défaut de l'outil.

`dsoxlab course` affiche **tout le cours** par défaut (0.9.10). L'apprenant
peut demander **une section à la fois** avec `--next`, `--prev` et `--section`,
et l'outil retient où il s'est arrêté. `course.yaml` est ce qui déclare
soi-même ces sections :

```yaml
sections:
  - id: navigation
    title: Se déplacer dans l'arborescence
    file: course/01-navigation.md
```

Sans lui, `--next` et `--section` découpent `README.md` selon ses titres.

---

## Les schémas, dans l'éditeur et en CI

Deux schémas JSON décrivent le même contrat, et un test les confronte au parseur
dans les deux sens pour qu'ils ne dérivent pas :
[`schemas/meta.schema.json`](../schemas/meta.schema.json) et
[`schemas/lab.schema.json`](../schemas/lab.schema.json).

```yaml
# yaml-language-server: $schema=https://raw.githubusercontent.com/stephrobert/dsoxlab/main/schemas/lab.schema.json
id: mon-lab
title: Mon lab
```

Tout éditeur qui fait tourner `yaml-language-server` complète alors les champs et
souligne les fautes à la frappe. En CI, la validation se fait sans installer
dsoxlab :

```bash
uvx check-jsonschema \
  --schemafile https://raw.githubusercontent.com/stephrobert/dsoxlab/main/schemas/lab.schema.json \
  $(find labs -name lab.yaml)
```

Remplacez `main` par un tag de version dans l'URL pour figer le schéma.

---

## Pour aller plus loin

- [Le contrat v1, champ par champ](./contract-v1.fr.md)
- [Où dsoxlab écrit](./files.fr.md)
- [L'infrastructure, pour le formateur](./trainer.fr.md)
