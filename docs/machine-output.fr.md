# La sortie machine

**Public :** vous écrivez quelque chose qui *lit* dsoxlab : une extension
d'éditeur, un tableau de bord, une étape de CI, un script de suivi. Cette page
est le contrat sur lequel vous pouvez vous appuyer, et la seule partie de la
sortie faite pour être analysée.

**Langue :** [English](./machine-output.md) · [Français](./machine-output.fr.md)

Tout le reste de ce que dsoxlab affiche est fait pour des yeux : des tableaux
Rich dont la largeur suit le terminal, des couleurs, des barres de progression.
C'est fait pour bouger. `--json` rend un document à la place, et cette page dit
ce qu'il y a dedans.

---

## Trois règles

**1. La sortie standard porte le document, et rien d'autre.** En mode `--json`,
le rappel du contexte actif, les astuces et l'avis de mise à jour partent tous
sur la sortie d'erreur. `json.loads(stdout)` fonctionne donc sans rien retirer,
et c'est exactement ainsi que la suite de tests l'exige : un message glissé
devant le document, ou une barre de progression restée derrière, la fait lever.

**2. Chaque document porte un `schema`.** C'est son premier champ, et il dit à
un consommateur s'il parle la même langue avant qu'il ne lise le reste. La
valeur courante est **1**.

**3. Un verdict se lit dans une clé et un état, jamais dans un libellé.** Les
contrôles et les anomalies portent un identifiant stable (`key`) et, quand il y
a verdict, un état en jeton (`ok`, `failed`, `choice_required`). Le libellé
traduit est posé *à côté*, pour l'affichage. Aucune intégration ne devrait avoir
à analyser du français ou de l'anglais pour savoir si c'est vert ou rouge.

Et une conséquence qui mérite d'être dite à part : **`--json` change la forme de
la sortie, jamais le verdict ni le code de retour.** Un `check` sur un lab en
échec sort en 1 avec ou sans lui ; `validate-structure` sort en 1 dès qu'un lab
échoue ; `doctor` sort en 0 dans les deux modes et met son verdict dans `ok`
(c'est `--strict`, et non `--json`, qui en fait un code de sortie).
Sur une erreur *dure* : identifiant de lab inconnu, `meta.yml` illisible, la
sortie standard reste vide, la cause part sur la sortie d'erreur, et le code ne
bouge pas. Lisez le code de retour d'abord.

C'est pourquoi les codes ont leur propre page :
**[les codes de sortie](./exit-codes.fr.md)** donne la table complète, avec ce que
chacun signifie *et* le geste qu'il appelle — `7` se réessaie, `9` se répare,
`10` se remesure.

---

## Les commandes qui prennent `--json`

| Commande | Document | Codes de retour |
| --- | --- | --- |
| `dsoxlab list-labs` | le catalogue | 0 |
| `dsoxlab show <id>` | un lab et l'état de son runtime | 0, ou 1 si l'identifiant est inconnu (aucun document) |
| `dsoxlab progress` | le catalogue et un résumé de progression | 0 |
| `dsoxlab next` | le lab suggéré et ce qui reste | 0, ou 1 sans contexte actif (aucun document) |
| `dsoxlab scores` | l'historique des notes et les verdicts d'examen | 0 |
| `dsoxlab check <id>` | le résultat des tests et la note | 0, ou 1 si le lab échoue (le document est rendu quand même) |
| `dsoxlab status [<id>]` | l'état du lab actif ou nommé | 0, ou 1 si l'identifiant est inconnu (aucun document) |
| `dsoxlab infra status` | la joignabilité SSH des hôtes déclarés | 0, ou 1 dès qu'un hôte déclaré ne répond pas (le document est rendu quand même) |
| `dsoxlab doctor` | le diagnostic de l'environnement | 0, toujours : le verdict est dans `ok`. Avec `--strict`, 9 (un requis échoue) ou 10 (un requis n'a pas pu être mesuré) |
| `dsoxlab validate-structure` | chaque anomalie de contrat trouvée | 0, ou 1 dès qu'un lab échoue (le document est rendu quand même) |
| `dsoxlab push` | accusé de réception du portail (ou simulation hors ligne) | 0, ou 1 en cas d'erreur (aucun document) |
| `dsoxlab support` | le rapport de diagnostic anonymisé | 0 |

`doctor --json --fix` est refusé, et le dit sur la sortie d'erreur : les
commandes de remédiation écrivent sur la sortie standard, et le document en
deviendrait illisible. On lit le diagnostic d'abord, on agit ensuite.

---

## `push --json`

Seul un envoi explicite transmet les preuves du catalogue sélectionné.
Le document est un accusé de réception, pas un import de progression distante.
En cas de succès, le schéma 1 porte `dry_run: false`, `added` (ajouts),
`duplicates` (doublons), `excluded` (motif vers nombre d'écarts),
`revision`, `replayed`, `total`, `degraded` et `written`.
`written: false` indique que le magasin distant contenait déjà les preuves
fusionnées. `total` est le total du magasin distant, pas le nombre de labs
validés localement. `push --dry-run --json` rend plutôt `dry_run: true`,
`eligible` et `excluded`, sans requête au portail ni connexion nécessaire.
`push --history --json` rend `schema: 1` et `syncs`, les derniers envois gardés
dans `~/.local/state/dsoxlab/<repo-id>/envois.jsonl` (compteurs, date, hôte du
portail et code d'erreur seulement), le plus récent en premier. Il lit ce
fichier et ne contacte aucun portail.
Aucun jeton, contenu de preuve ou identité n'est émis. En cas d'erreur,
lire le code de sortie et stderr, sans annoncer un envoi confirmé.

## L'objet lab

Cinq documents (`list-labs`, `show`, `progress`, `next` et `check`) embarquent
le même objet lab. Il est décrit une fois, ici.

| Champ | Type | Sens |
| --- | --- | --- |
| `id` | chaîne | l'identifiant du lab, unique dans le catalogue, et la clé que prennent les commandes |
| `title` | chaîne | titre d'affichage, dans la langue du catalogue |
| `section` | chaîne | la section d'appartenance, `repo.category` par défaut |
| `bloc` | entier ou null | le bloc pédagogique, dérivé de la position dans le `meta.yml` |
| `bloc_order` | entier ou null | le rang dans ce bloc : c'est l'ordre que suit `next` |
| `level` | chaîne | niveau libre (`l1`, `rhcsa`…) |
| `type` | chaîne | `lab`, `challenge`, `capstone` ou `validation` |
| `status` | chaîne | `published` ou `draft` (0.9.3), tel que le `lab.yaml` le déclare. Un brouillon n'apparaît que sous `list-labs --drafts`, ou quand il est nommé (`show`, `check`) ; `progress` et `next` n'en portent jamais. Une valeur inconnue passe telle quelle, comme `type` |
| `exam_passing_score` | entier ou null | seuil de réussite, en pourcentage du barème. `null` sur un lab ordinaire |
| `difficulty` | chaîne ou null | libre, jamais validé |
| `estimated_time` | chaîne ou null | libre, par exemple `"30m"` |
| `skills` | liste de chaînes | jamais vide : le validator l'exige |
| `distros` | liste de chaînes | jamais vide, de même |
| `prerequisites` | liste de chaînes | les identifiants des labs que celui-ci suppose joués — vide pour la plupart, parlant sur un capstone, qui croise plusieurs leçons et ne peut en nommer qu'une dans `doc_url` |
| `transfer_of` | chaîne ou null | l'identifiant du lab dont celui-ci est une variante de transfert, `null` sur tout autre lab. Une variante garde son identifiant et ses résultats ; la relation ne change rien aux scores ni à l'export |
| `doc_url` | chaîne | le guide en ligne, en `http` ou `https` |
| `path` | chaîne | chemin **absolu** du répertoire du lab, pour qu'un éditeur puisse ouvrir ses fichiers |
| `runtime.type` | chaîne | `shell` ou `vm` |
| `runtime.session` | chaîne | `target` ou `local` |
| `runtime.target` | chaîne ou null | l'hôte cible résolu, `null` sur un lab `shell` |
| `runtime.workdir` | chaîne | répertoire de travail, relatif à `path` |
| `best_score` | objet ou null | `{"points": entier, "max": entier}`, ou `null` quand le lab n'a **jamais été tenté** |

`best_score: null` n'est pas un zéro. Un lab jamais joué et un lab joué puis raté
sont deux états différents, et une interface qui les confond raconte à
l'apprenant quelque chose de faux.

---

## `list-labs`

```json
{
  "schema": 1,
  "labs": [ { "id": "l1-first-terminal", "…": "…" } ],
  "count": 20
}
```

| Champ | Type | Sens |
| --- | --- | --- |
| `labs` | liste d'objets lab | filtrée par les options et par le contexte actif |
| `count` | entier | la taille de `labs`, pour qu'un consommateur n'ait pas à la calculer |

## `show`

```json
{
  "schema": 1,
  "lab": { "id": "l1-first-terminal", "…": "…" },
  "status": "ready"
}
```

| Champ | Type | Sens |
| --- | --- | --- |
| `lab` | objet lab | avec son `best_score` |
| `status` | chaîne ou null | `ready`, `stopped`, ou `null` quand le runtime ne sait pas répondre |

`status` est un jeton, pas une phrase : il ne suit pas la langue d'affichage.

## `progress`

```json
{
  "schema": 1,
  "labs": [ { "…": "…" } ],
  "summary": { "total": 84, "attempted": 12, "points": 940, "max_points": 1200 }
}
```

| Champ | Type | Sens |
| --- | --- | --- |
| `labs` | liste d'objets lab | triée par `bloc`, puis `bloc_order`, puis `id` |
| `summary.total` | entier | labs dans le périmètre |
| `summary.attempted` | entier | labs qui portent au moins un résultat |
| `summary.points` | entier | points obtenus, sommés sur les seuls labs tentés |
| `summary.max_points` | entier | le barème de ces mêmes labs |

## `next`

```json
{
  "schema": 1,
  "context": { "section": "l1", "level": null },
  "next": { "id": "l1-first-terminal", "…": "…" },
  "all_done": false,
  "remaining": 12
}
```

| Champ | Type | Sens |
| --- | --- | --- |
| `context.section` | chaîne | la section active : `next` en exige une, et sort en 1 sans |
| `context.level` | chaîne ou null | le niveau actif, s'il y en a un |
| `next` | objet lab ou null | le premier lab sans résultat enregistré, dans l'ordre pédagogique |
| `all_done` | booléen | vrai seulement si la section porte des labs et que tous ont un résultat |
| `remaining` | entier | labs sans aucun résultat enregistré |

`all_done` et `next: null` ne disent pas la même chose : une section vide rend
elle aussi `next: null`, et un consommateur qui féliciterait l'apprenant
fêterait un parcours qui n'a jamais commencé.

## `scores`

```json
{
  "schema": 1,
  "results": [
    {
      "lab_id": "aws-provider-aws-first-ec2",
      "section": "aws",
      "score": 100,
      "max_score": 100,
      "passed_tests": 11,
      "total_tests": 11,
      "hints_used": 0,
      "validated_at": "2026-08-13T13:30:12.831759+00:00",
      "exam": null
    }
  ],
  "count": 1
}
```

| Champ | Type | Sens |
| --- | --- | --- |
| `results` | liste | les plus récents d'abord, bornée par `--top` |
| `results[].score` / `max_score` | entier | la note enregistrée et son barème |
| `results[].passed_tests` / `total_tests` | entier | ce que pytest a rapporté |
| `results[].hints_used` | entier | indices pris, c'est-à-dire ce qui a fait baisser la note |
| `results[].validated_at` | chaîne | ISO 8601, en UTC |
| `results[].exam` | objet ou null | `null` sur un lab ordinaire ; sinon `{"passing_score", "percentage", "passed"}` |

`exam: null` veut dire *ce n'est pas un examen*, et ce n'est délibérément pas
`false` : un lab ordinaire n'est pas un examen recalé. La comparaison derrière
`passed` se fait en entiers, jamais sur un pourcentage arrondi : un seuil
d'examen ne s'arrondit pas en faveur du candidat.

## `export`

`scores` est un **affichage** : il montre les résultats les plus récents,
bornés par `--top` et par la base à cinquante. `export` est un **document** :
tout, dans l'ordre chronologique, sans rien laisser à déduire au lecteur.

```json
{
  "schema": "dsoxlab-evidence-v1",
  "generated_at": "2026-09-28T09:03:07.929397+00:00",
  "producer": { "name": "dsoxlab", "version": "0.2.5" },
  "catalog": {
    "id": "linux-dsoxlab-training",
    "version": "ed1ee568c866f38a4ccee04b356902e32c38de6b"
  },
  "results": [
    {
      "catalog": "linux-dsoxlab-training",
      "lab_id": "l2-swap-management",
      "lab_type": "lab",
      "section": "l2",
      "validated": true,
      "score": 100,
      "max_score": 100,
      "passed_tests": 5,
      "total_tests": 5,
      "hints_used": 0,
      "attempted_at": "2026-09-14T08:12:44.102931+00:00",
      "exam": null
    }
  ],
  "count": 1
}
```

| Champ | Type | Sens |
| --- | --- | --- |
| `generated_at` | chaîne | quand le document a été produit, ISO 8601, UTC |
| `producer.version` | chaîne | le dsoxlab qui l'a produit |
| `catalog.id` | chaîne | le `repo.id` du catalogue, ou le nom du répertoire si le `meta.yml` est illisible |
| `catalog.version` | chaîne ou null | la révision du catalogue — son commit git aujourd'hui, `null` hors d'un dépôt git. Avec elle, un score obtenu sur une version antérieure d'un lab se reconnaît |
| `results[].catalog` | chaîne | répété sur chaque ligne, pour que des lignes de plusieurs catalogues puissent se fondre |
| `results[].lab_type` | chaîne ou null | `lab`, `challenge` ou `capstone` — jamais `validation`, que l'export écarte ; `null` quand le lab n'existe plus dans le catalogue |
| `results[].validated` | booléen | **le verdict, énoncé** — voir plus bas |
| `results[].attempted_at` | chaîne | quand l'apprenant a tenté le lab, ISO 8601, UTC |
| `results[].exam` | objet ou null | comme dans `scores` |
| `results[].failed_checks` / `blocking_failed` | tableau de chaînes | les contrôles qui ont échoué, et le sous-ensemble qui refuse une épreuve ; vide sur une ligne écrite avant la 0.7.0 |
| `results[].attempt_id` | chaîne ou null | un uuid4 généré pour chaque tentative enregistrée, afin qu'un même résultat reçu deux fois (par fichier, puis par push) se reconnaisse |
| `results[].lab_digest` | chaîne ou null | 16 caractères hexadécimaux : un SHA-256 de `lab.yaml`, de `challenge/tests/**` (trié, caches exclus) et de `challenge/hints.yaml` s'il existe. Il ne dépend pas de git |
| `results[].catalog_revision` | chaîne ou null | la révision du catalogue **au moment du check**. `catalog.version` garde son sens : la révision à la production du document |
| `results[].not_evaluated` | tableau de chaînes ou null | les noms des vérifications **bloquées** (erreur de fixture, phase `setup`, ou erreur de collecte), au même format que `failed_checks`, dont c'est un sous-ensemble (une erreur de collecte, qui n'a pas de nom de test, garde son identifiant) : le score les compte en échec. Un test sauté n'y figure pas. 20 noms au plus |
| `results[].hints_seen` | tableau ou null | les indices pris pour ce lab à ce moment, sous la forme `{"index", "id", "criterion"}` : `index` est la position (à partir de 0), `id` l'`id` lu dans `hints.yaml` (`null` s'il est absent), `criterion` vaut `null` tant qu'un indice n'est pas rattaché à un critère. `[]` veut dire qu'aucun n'a été pris. 20 entrées au plus |
| `results[].criteria` | tableau ou null | une entrée par critère : `{"id", "state", "phase", "mention", "observation"}` |
| `count` | entier | le nombre de lignes, toujours égal à la longueur de `results` |

**Ajouté en 0.8.0, par extension compatible.** `attempt_id`, `lab_digest`,
`catalog_revision`, `not_evaluated`, `hints_seen` et `criteria` sont ajoutés à
chaque ligne. Le nom du schéma reste `dsoxlab-evidence-v1`, et aucun champ
existant ne change de sens. Sur une ligne écrite avant la 0.8.0, les six valent
`null` : **`null` veut dire inconnu, jamais aucun**, alors que `[]` dit qu'il n'y
avait réellement rien.

Dans `criteria`, `id` est l'identifiant du test pytest **sans son chemin de
fichier**, réduit aux lettres, chiffres et `_ . : [ ] -` (128 caractères au
plus) : deux cas en échec d'un même test paramétré sont donc deux critères
distincts. `state` vaut `satisfied`, `unsatisfied`, `not_evaluated` ou `skipped`. Une
erreur de fixture ou de collecte est *non évaluée* : la vérification a été
bloquée, ce qui n'est pas un échec de l'apprenant. Un test sauté (`skip`,
`xfail`) est *skipped* : rien n'a été bloqué, il ne s'applique simplement pas. `phase` vaut `setup`, `call`, `teardown`
ou `collect`. `mention` vaut `teardown_error` quand un test a réussi mais que
son nettoyage a échoué. `observation` est le message **que l'auteur du lab a
écrit** dans l'assertion, ou `null` : le texte d'une
exception technique, un identifiant de test avec chemin ou une sortie brute de
pytest n'apparaissent jamais.

**`observation` ne porte que la PREMIÈRE ligne de ce message, bornée à
280 caractères, et cela vaut aussi sur un lab `full`.** L'écran et l'export ne
disent donc pas la même chose : un lab guidé affiche le message entier, ce
document n'en garde que sa première ligne. C'est voulu, et pour deux raisons.
Une preuve atteste *ce qui a été mesuré*, elle n'est pas un support de cours :
un portail qui en affiche cent n'a besoin que de l'intitulé du reproche. Et un
message d'assertion peut tenir vingt lignes, avec des blocs de commandes, qui
gonfleraient chaque ligne d'historique sans rien prouver de plus. Seule la
politique `verdict` (une épreuve) met `observation` à `null`.

`criteria` n'est pas tronquée, car la couper
ferait disparaître des preuves sans le dire ; elle est bornée par le nombre de
tests du lab.

Quatre choses que ce document dit, et que `scores --json` laissait deviner :

**`validated` est explicite.** Une tentative mesurée mais ratée est inscrite
elle aussi — c'est voulu, un échec fait partie de l'historique — et la colonne
de la base s'appelle pourtant `validated_at`. Le consommateur devait déduire la
validation de `passed_tests == total_tests`, règle qui n'était écrite nulle
part. Elle l'est désormais une fois, dans le moteur : tous les tests passés
**et au moins un test joué**. Sans cette seconde moitié, un lab dont rien n'a
pu tourner serait « validé » à 0 sur 0.

**Le catalogue est nommé, sur chaque ligne.** Les identifiants de labs sont
distincts d'un catalogue à l'autre aujourd'hui, mais aucun contrat ne le
garantit, et un consommateur qui en fusionne plusieurs ne peut pas s'appuyer
là-dessus.

**`lab_type` est joint.** Il décide si la ligne se lit comme une pratique
(`lab`) ou comme une preuve (`challenge`, `capstone`). Le joindre depuis sa
propre copie du catalogue ne marche que tant que les versions coïncident.

**Rien n'est tronqué.** Un document qui s'arrête sans le dire est pire qu'un
document absent, parce que celui qui le lit croit tout avoir.

**Le schéma est un nom, pas un numéro.** `"dsoxlab-evidence-v1"` plutôt que
`1`, et c'est le seul endroit du projet où c'est le cas : ce document **quitte**
dsoxlab. Il atterrit dans un navigateur, un LMS, un outil de suivi, un fichier
qu'on rouvre trois mois plus tard — des endroits où `{"schema": 1}` ne dit pas
de quoi il est le schéma 1. Un document portable se nomme lui-même.

**Et il ne nomme aucun portail.** Aucun domaine, aucun site, aucune URL n'y
figure. dsoxlab produit une preuve, il ne décide pas qui la consomme. C'est la
condition pour qu'un formateur autre que l'auteur du catalogue s'en serve — et
un test l'affirme, plutôt que de nous faire confiance pour y penser.

Les labs de `lab_type: validation` en sont exclus : ils défendent un guide
publié et ne notent personne, donc ils n'ont pas leur place parmi les preuves
de pratique de quelqu'un. Depuis la 0.3.0 ils n'inscrivent plus rien, mais une
base écrite avant peut en porter.

### Un lab, une preuve — `--lab`, `--out`

Le lien vers un portail est la façon la plus directe de remettre un résultat, et
elle ne suffit pas : un terminal qui ne rend pas les URL cliquables, un
navigateur sur une autre machine, un environnement isolé, un formateur qui
collecte à sa manière, un apprenant qui archive la sienne. Trois transports donc
— lien, fichier, copier-coller — et **un seul format**, pour qu'aucun
consommateur n'ait à en gérer deux pour lire la même chose.

```bash
dsoxlab export --lab lvm-extend-persist              # le document, sur stdout
dsoxlab export --lab lvm-extend-persist -o preuve.json
dsoxlab export -o historique.json                    # ou tout l'historique
```

`--lab` rend la **dernière tentative enregistrée** de ce lab — ce qui s'est
passé, pas le résultat le plus flatteur — dans le même document, avec
`count: 1`. L'enveloppe est identique, et un test l'exige : qui sait lire l'un
sait lire l'autre.

| Situation | Ce qui se passe |
| --- | --- |
| le lab est inconnu | sortie 1, le message nomme le lab, stdout reste vide |
| le lab n'a jamais été tenté | sortie 1, un message **différent** : un lab inconnu se cherche, une preuve absente se gagne |
| le lab est en `lab_type: validation` | sortie 1 : il défend un guide et ne note personne, donc il n'atteste rien |

`--out` écrit le document dans un fichier et laisse la **sortie standard vide**,
pour qu'un appelant qui la redirige reçoive du JSON et rien d'autre ; la
confirmation part sur stderr. Trois précautions, chacune pour un accident déjà vu
ailleurs : rien n'est écrasé sans `--force` (une preuve remplacée en silence est
une preuve perdue), un lien symbolique n'est jamais suivi (écrire « dans » un
lien écrit ailleurs, à un endroit qu'on n'a pas nommé), et l'écriture est
atomique (un Ctrl-C ne laisse pas un JSON coupé au milieu d'une accolade, qui se
lit comme un fichier valide jusqu'à ce qu'on le parse).

### Si vous consommez ces preuves

C'est un **résultat local**, pas un certificat. Il atteste qu'une suite de tests
est passée sur une machine à un instant ; il ne dit rien de qui était au clavier,
de l'intégrité de cette machine, ni du fait que le fichier n'a pas été modifié
ensuite. Un portail qui le traiterait comme une preuve d'identité bâtirait sur du
sable.

Donc, de votre côté :

- **validez le schéma** avant de lire quoi que ce soit, en commençant par la
  chaîne `schema` ;
- **imposez une taille maximale** avant tout décodage — 32 Ko est ce qu'un
  portail a retenu pour un fragment d'URL, 1 Mo pour un fichier ;
- **refusez les champs inconnus** si votre politique le demande (les ajouts de
  champs sont compatibles ici : c'est donc un choix, pas une obligation) ;
- **n'interprétez jamais une valeur comme du HTML ou une commande** :
  `catalog.id`, `lab_id` et `section` viennent d'un catalogue non fiable.
  Affichez-les comme du texte ;
- **demandez confirmation** plutôt que d'importer en silence.

### Remettre un résultat — le lien après `submit`

Quand un catalogue déclare [un portail](./contract-v1.fr.md#learning-optionnel),
un `submit` réellement enregistré se termine par un lien :

```text
✔ Soumission enregistrée : 100/100 pts. Tous les tests sont passés.

Portail déclaré par ce catalogue :
  formation.example.org

Rien n'a été envoyé par dsoxlab. Ouvrez ou copiez ce lien pour ajouter le résultat :
https://formation.example.org/mon-apprentissage/#dsoxlab=eyJzY2hlbWEiOiJkc294…
```

**Rien n'est envoyé par dsoxlab.** Aucun navigateur n'est ouvert, aucune requête n'est
faite, aucun nom n'est résolu — un test le vérifie pour chacun. Ce n'est pas une
question de principe : dsoxlab tourne dans WSL, dans VirtualBox, sur une VM
distante en SSH, sur une instance cloud. Le navigateur n'est souvent pas sur la
même machine, et le portail souvent pas joignable depuis là où l'outil tourne. Un
lien que l'apprenant emporte marche dans tous ces cas ; un pont `localhost` dans
aucun.

| Choix | Pourquoi |
| --- | --- |
| un **fragment**, `#dsoxlab=…`, jamais `?dsoxlab=…` | le fragment reste dans le navigateur : il ne part pas dans la requête HTTP, donc il n'apparaît dans aucun journal de serveur, de reverse proxy ni de CDN |
| **base64url sans remplissage** | `+`, `/` et `=` ne traversent pas un fragment d'URL indemnes |
| **aucune compression** | la preuve pèse moins d'un kilo-octet (mesuré : 434 caractères de JSON, 579 encodés). Un décompresseur à l'arrivée serait une surface d'attaque — une charge pathologique se décompresse en gigaoctets — pour rien |
| le **même** document Evidence v1, `count: 1` | un seul format ; qui sait lire le fichier sait lire le lien |
| l'**hôte affiché à part** | ce qu'on lit d'une URL de 600 caractères, c'est son début. Nommer l'hôte en clair est ce qui permet à l'apprenant de voir **où** sa preuve irait |

**Après une tentative ratée aussi.** Le lien s'affiche que le lab soit validé ou
non : une preuve atteste ce qui s'est passé, et un portail sait en faire une file
de révision. Ne montrer que les réussites fabriquerait un historique flatteur, et
l'export complet porte déjà les échecs.

Si le portail déclaré ne passe pas [la politique du portail](./security.fr.md),
**aucun lien n'est affiché** — la raison l'est, sans recopier la chaîne fautive —
et `dsoxlab export --lab <id> --out preuve.json` reste le chemin universel. De
même si la charge dépassait un jour 32 Ko.

### Si vous recevez ce lien

Le fragment est à vous de lire, et ce choix ne vous rend pas digne de confiance :
votre propre JavaScript le lit. La charge ne porte donc que des données
pédagogiques, et de votre côté :

1. lisez le fragment **avant** tout ce qui déclare une page vue, et nettoyez
   l'URL par `history.replaceState` — sinon l'URL entière, preuve comprise, part
   avec votre mesure d'audience ;
2. contrôlez la longueur encodée **avant tout décodage** (32 Ko est un plafond
   raisonnable) ;
3. validez le schéma, puis demandez confirmation à l'utilisateur. Rien ne doit
   être importé en silence ;
4. affichez chaque valeur par `textContent`, jamais comme du HTML : `catalog.id`,
   `lab_id` et `section` viennent d'un catalogue que vous ne contrôlez pas ;
5. traitez-la comme un **résultat local**, pas un certificat : elle ne dit rien
   de qui était au clavier, ni du fait que la charge n'a pas été modifiée en
   chemin.

### Ce que ce document ne doit jamais porter

Un catalogue est une **entrée non fiable** : `dsoxlab catalog add <url>` clone
un dépôt git arbitraire — la règle et ses conséquences sont écrites une fois,
dans [le modèle de menace](./security.fr.md). Et ce document est fait pour
quitter la machine. Ces
deux faits ensemble imposent une règle : la preuve ne transporte que des
données pédagogiques, construites par **allowlist positive** — jamais en
sérialisant un objet interne dont on retirerait ensuite quelques clés, car le
prochain champ ajouté à cet objet partirait en silence.

Jamais présents, et tenus par des tests qui échouent s'ils apparaissent :

| Exclu | Pourquoi |
| --- | --- |
| chemins absolus, `$HOME` | un chemin publie un nom d'utilisateur, parfois un nom de famille, et l'arborescence d'une machine |
| hostname, IP, MAC | la preuve décrit un travail, pas un poste |
| variables d'environnement | un environnement est un réservoir à secrets |
| sortie pytest brute | elle contient des chemins, des noms, parfois des secrets. Le document porte des compteurs, jamais le texte qui les a produits |
| provider, cible, inventaire, SSH | précisément les champs qui désignent des machines et les accès à ces machines |
| toute identité d'apprenant | ni nom, ni email, ni identifiant de compte — rattacher une preuve à une personne appartient au portail, pas à dsoxlab |

`catalog.path` figurait dans un premier jet de ce document et en a été retiré
pour cette raison : `id` et `version` identifient le catalogue, et le
destinataire n'a aucun usage de l'endroit où il se trouve sur le disque.

**Le catalogue peut décrire ses labs. Il ne peut jamais décider ce que dsoxlab
exporte.** Aucun template, aucun champ supplémentaire, aucun callback, aucun
en-tête, aucune commande.

Une conséquence pour le consommateur : `catalog.id`, `lab_id` et `section`
viennent **de ce catalogue non fiable**. Ce sont des données pédagogiques, et
ce sont malgré tout des chaînes contrôlées par un tiers. Échappez-les avant de
les afficher, comme toute entrée externe.

### Ce que `push` envoie d'une tentative

`dsoxlab push` n'envoie pas le document d'export : il réduit chaque ligne au
modèle que le portail garde, et n'émet jamais une ligne que le portail
écarterait (une seule ligne écartée vide tout le magasin à la relecture). Depuis
la 0.8.0, une preuve poussée porte aussi, tout cela additif et à `null` quand
c'est inconnu :

| Champ | Sens |
| --- | --- |
| `attempt_id` | l'uuid4 de la tentative |
| `lab_digest` | l'empreinte de 16 hexadécimaux du lab tel qu'il était |
| `not_evaluated` | les vérifications bloquées, 20 noms au plus |
| `hints_seen` | `{index, id, criterion}` par indice pris ; `null` au-delà de 20 |
| `criteria` | **seulement `{id, state}`** par critère (ni observation, ni phase, ni mention) ; `null` au-delà de 40 critères |

Un champ mal formé devient `null` et ne fait jamais refuser une ligne. Une liste
trop longue vaut `null` plutôt qu'une liste tronquée, qui se donnerait pour
complète. À la fusion avec le compte, la clé reste le triplet catalogue, lab,
date de tentative : une ligne locale qui porte un `attempt_id` **remplace** la
même tentative détenue sans identifiant (elle est enrichie, pas ajoutée), jamais
l'inverse, et deux lignes de même `attempt_id` mais de dates différentes restent
deux lignes.

Le portail garde au plus 1 500 000 octets bruts et 350 000 octets compressés de
preuves, mesurés sur la charge où le magasin est une chaîne échappée. Mesuré
ainsi : une ligne typique pesait environ 630 octets avant la 0.8.0 (environ
2 380 tentatives tiennent) et environ 1 560 octets avec douze critères (environ
960 tentatives) ; une ligne dont toutes les listes sont au maximum pèse environ
7 700 octets (environ 190 tentatives).

**Avant de refuser, `push` allège ce qu'il envoie**, des tentatives les plus
anciennes aux plus récentes et seulement autant qu'il le faut : le `criteria` de
la ligne la plus ancienne passe à `null`, puis si cela ne suffit pas son
`hints_seen`, puis son `not_evaluated`, puis la ligne suivante, jusqu'à ce que
les deux limites tiennent. Il ne tronque jamais une liste, ne retire jamais une
ligne, ne touche jamais un champ v1 (compteurs, `validated`, `failed_checks`,
`blocking_failed`) et ne modifie jamais la base locale. `push` dit combien de
tentatives anciennes sont parties sans leur détail. À la fusion, la ligne la plus
riche gagne pour un même `attempt_id` : une ligne allégée n'écrase jamais un
détail que le compte porte déjà, et une ligne locale qui en a davantage le
rétablit. Pousser de nouveau n'écrit donc rien. Le plancher est le format v1
lui-même : environ 2 380 tentatives à 630 octets. Au-delà, même allégé au
maximum, `push` refuse avant d'envoyer et dit quelle limite.

## `check`

```json
{
  "schema": 1,
  "lab": { "id": "premiers-pas", "…": "…" },
  "check": {
    "ok": true,
    "passed": 3,
    "total": 3,
    "score": 100,
    "max_score": 100,
    "output": "=== test session starts ===\n…"
  }
}
```

| Champ | Type | Sens |
| --- | --- | --- |
| `check.ok` | booléen | tous les tests passent |
| `check.passed` / `total` | entier | tests réussis, tests joués |
| `check.score` / `max_score` | entier | la note enregistrée dans la base du catalogue |
| `check.recorded` | booléen | si une note a réellement été mesurée et inscrite : `false` quand aucun test n'a pu tourner (`total` vaut 0), ce qui est une absence de mesure et non un zéro |
| `check.output` | chaîne | la sortie brute de pytest, où vit le détail d'un échec. **Vide pour un lab en `verdict`** (une épreuve) : voir `output_withheld` |
| `check.output_withheld` | booléen | `true` quand `output` est retenu parce que la politique `feedback` du lab est `verdict` ; un `output` vide seul se lirait « pytest n'a rien écrit » |
| `check.failed_checks` | tableau de chaînes | les noms des contrôles en échec, comme dans `export` |
| `check.criteria` | tableau ou null | une entrée par critère, `{id, label, state, phase, mention, observation}` ; `label` (0.13.9) est le libellé de l'auteur dans la langue de l'interface, ou le nom du test sans libellé déclaré, et `export` ne le porte pas ; `observation` suit la politique `feedback` du lab (`null` en `verdict`) ; `null` si inconnu |

La commande sort en 1 quand `ok` vaut faux, et rend le document quand même.

## `status`

L'état du lab actif, ou de celui qu'on nomme.

```json
{
  "schema": 1,
  "lab": "l2-swap-management",
  "state": "in_progress",
  "label": "en cours",
  "detail": "Le travail a commencé dans /chemin/challenge/work",
  "best_score": null,
  "max_score": null
}
```

| Champ | Type | Sens |
| --- | --- | --- |
| `lab` | chaîne ou null | l'identifiant du lab ; `null` quand aucun n'est actif |
| `state` | chaîne ou null | un **jeton stable**, voir la table ci-dessous |
| `label` | chaîne | le même état, traduit, pour les yeux |
| `detail` | chaîne | ce qui a été observé, et le geste qui suit |
| `best_score` / `max_score` | entier ou null | la meilleure note obtenue, s'il y en a une |

| `state` | Ce qu'il veut dire |
| --- | --- |
| `not_started` | rien n'est préparé pour ce lab |
| `ready` | l'environnement est prêt, et rien n'y a été touché |
| `in_progress` | le travail a commencé |
| `validated` | une note a été obtenue |
| `degraded` | un service déclaré ne tourne plus : le lab est injouable en l'état |

`state` et `label` sont séparés à dessein. Une intégration qui filtre sur
« validé » ne doit pas dépendre de la langue de qui a lancé la commande : le
jeton ne bouge pas, le libellé suit `DSOXLAB_LANG`.

`ready` et `in_progress` ne diffèrent que par le contenu du répertoire de
travail, comparé à l'empreinte que `run` a retenue au moment de le préparer.
Sur un lab `vm`, ce travail se fait sur la machine et aucune empreinte locale ne
le verrait : l'état y vaut `in_progress` dès la préparation, et le `detail` le
dit plutôt que de laisser croire à une mesure qui n'a pas eu lieu.

## `infra status`

Portait le nom `status` jusqu'en 0.1.67.


```json
{
  "schema": 1,
  "provider": "kvm",
  "hypervisor": { "queryable": true, "error": null },
  "hosts": [
    {
      "fqdn": "alma-rhcsa-1.lab",
      "ip": "10.10.10.11",
      "reachable": false,
      "reason": "Connection timed out",
      "domain": "alma-rhcsa-1",
      "domain_state": "shut off",
      "cause": "domain_not_running"
    }
  ],
  "summary": { "reachable": 0, "total": 1 }
}
```

| Champ | Type | Sens |
| --- | --- | --- |
| `provider` | chaîne ou null | le provider d'infra actif ; `null` sur un catalogue sans hôte |
| `hypervisor.queryable` | booléen | l'état des machines a-t-il pu être demandé au backend |
| `hypervisor.error` | chaîne ou null | pourquoi il ne l'a pas pu, le cas échéant |
| `hosts[].reachable` | booléen | SSH a répondu |
| `hosts[].reason` | chaîne ou null | la dernière ligne de l'échec SSH, quand il y en a eu un |
| `hosts[].domain` / `domain_state` | chaîne ou null | ce que dit l'hyperviseur, quand on peut le lui demander |
| `hosts[].cause` | chaîne | un **jeton stable** qui nomme le diagnostic, pas une phrase |
| `summary.reachable` / `total` | entier | hôtes qui ont répondu, hôtes déclarés |

La commande sort en 1 dès qu'un hôte déclaré ne répond pas, et rend le document
quand même : c'est justement lui qui dit lequel, et pourquoi.

Un catalogue sans bloc `infra:` est un cas normal, pas une erreur : il rend
`provider: null`, `hosts: []` et un résumé à zéro, et sort en 0.

## `doctor`

```json
{
  "schema": 1,
  "ok": true,
  "required": [
    {
      "key": "pytest",
      "state": "ok",
      "ok": true,
      "label": "pytest",
      "detail": "embarqué avec dsoxlab (celui qu'utilise « check »)",
      "fix": null,
      "fix_kind": null,
      "hint": null,
      "commands": [],
      "after": null,
      "warning": null
    }
  ],
  "informational": [
    {
      "key": "kvm",
      "state": "failed",
      "ok": false,
      "label": "virsh/KVM",
      "detail": "virsh introuvable",
      "fix": null,
      "fix_kind": null,
      "hint": null,
      "commands": ["sudo apt install libvirt-clients libvirt-daemon-system qemu-system-x86"],
      "after": null,
      "warning": null
    }
  ],
  "notes": ["Aucun lab de ce dépôt n'utilise de VM : les hyperviseurs ci-dessus sont informatifs."]
}
```

| Champ | Type | Sens |
| --- | --- | --- |
| `ok` | booléen | **le verdict**, et il ne porte que sur `required` |
| `required` | liste de contrôles | ce qui bloque *ce* catalogue |
| `informational` | liste de contrôles | composants dont ce catalogue n'a pas besoin, jamais une erreur |
| `notes` | liste de chaînes | phrases traduites qui expliquent *pourquoi* un composant est informatif ici |

Chaque contrôle :

| Champ | Type | Sens |
| --- | --- | --- |
| `key` | chaîne | **l'identité stable** : `python`, `pytest`, `shell`, `git`, `docker`, `egress`, `labs`, `lab_home`, et, sur un catalogue à labs `vm`, `provider`, `kvm`, `incus`, `terraform`, `tf_providers`, `ansible`, `collections`, `libvirt_pool`, `groupes`, `efi`, `cle_ssh`, `ssh_include`, `hw_virt`, `cpu_arch`, `resources`, `bridge_name` |
| `state` | chaîne | `ok`, `failed`, `choice_required` ou `unknown` |
| `ok` | booléen | la même chose que `state == "ok"`, gardé pour une lecture vert/rouge immédiate |
| `label` | chaîne | le nom du composant, traduit : pour l'affichage seulement |
| `detail` | chaîne | ce qui a été mesuré : une version, une ligne d'erreur, un compte |
| `fix` | chaîne ou null | la remédiation sous sa forme lisible ; `dsoxlab doctor --fix` joue les mêmes commandes token par token, sans shell |
| `fix_kind` | chaîne ou null | la catégorie de la remédiation : `automatic`, `manual` (affichée, jamais exécutée), `needs_relogin` ou `needs_reboot` (exécutée, mais le contrôle reste rouge jusqu'à la reconnexion ou au redémarrage) |
| `hint` | chaîne ou null | un geste que seul un humain doit poser : une page d'installation, une décision |
| `commands` | tableau de chaînes | les commandes que `doctor` affiche pour ce contrôle, une par ligne, prêtes à coller, `sudo` compris ; vide quand il n'y a rien à lancer. Sur la famille RHEL elles passent par `dnf`, sur Debian et Ubuntu par `apt` (lu dans `/etc/os-release`) |
| `after` | chaîne ou null | la `key` du contrôle à réparer d'abord : celui-ci n'a pas pu mesurer sans lui (le pool sans libvirt), d'où son `state` à `unknown` |
| `warning` | chaîne ou null | une remarque sur un contrôle vert (un Terraform plus ancien que la dernière version) ; jamais un échec |

Depuis la 0.9.5, `resources` passe dans `informational` quand la machine est
trop petite pour **tout** le catalogue : un lab ne monte souvent qu'une machine,
et `provision --host` le permet. `start <lab>` reste bloquant sur la mémoire
qu'exige son propre lab.

`state: choice_required` existe parce qu'une décision n'est pas une panne : un
catalogue qui déclare plusieurs providers sans qu'aucun soit choisi bloque bien
le provisionnement, mais rien n'est cassé, et l'afficher en rouge reviendrait à
traiter un choix comme une avarie.

`state: unknown` existe parce qu'une sonde impossible ne prouve rien, dans
aucun sens : un contrôle dont la mesure a échoué (un `/proc/meminfo` illisible,
un pool libvirt qui ne répond pas) n'est ni le vert rassurant d'un `ok` non
mérité, ni le rouge accusateur d'une panne non prouvée. Son champ `ok` vaut
`false`, puisque rien n'a été vérifié, mais il ne compte pas dans le verdict
global.

`ok` ne porte que sur `required`, délibérément. Un hyperviseur que ce catalogue
n'utilisera jamais n'a pas à peindre en rouge une machine qui va très bien.

`fix` et `hint` restent séparés à dessein : l'un est une commande, l'autre une
phrase. Les fondre ferait exécuter une URL de documentation par une
automatisation.

`fix_kind` est ce qu'une automatisation doit lire avant d'agir sur `fix` :
une remédiation `manual` n'est jamais exécutée par `--fix`, et une
`needs_relogin` ou `needs_reboot` réussit alors que son contrôle continue de
rapporter `failed` jusqu'à la reconnexion ou au redémarrage. C'est un effet
différé, pas un échec.

### Le code de sortie, et les deux modes

Par défaut, `doctor` sort en **0 quoi qu'il arrive** : le verdict est dans `ok`.
C'est le bon choix pour un humain — un diagnostic n'est pas un échec — mais il
rend la commande inutilisable comme portail, un script devant lire le document
pour savoir si quelque chose manque.

`--strict` traduit le diagnostic en code de sortie. Il ne change **rien**
d'autre : le tableau et le document restent rendus à l'identique, avant que le
code ne tombe.

| Mode | Code | Quand |
| --- | --- | --- |
| `doctor` | `0` | toujours, y compris quand un requis échoue |
| `doctor --strict` | `0` | tous les contrôles requis sont `ok` |
| `doctor --strict` | `9` | au moins un requis est `failed` ou `choice_required` |
| `doctor --strict` | `10` | aucun échec, mais au moins un requis est `unknown` |

Deux codes plutôt qu'un, parce que les deux situations appellent des gestes
différents : `9` se répare, `10` se remesure. Un environnement dont une sonde
n'a pas abouti n'est pas validé pour autant — c'est précisément ce qu'un script
de construction d'image ne doit pas confondre avec un succès.

`9` l'emporte quand les deux coexistent : une certitude est plus forte qu'une
ignorance.

`--strict` se combine à `--json`, et l'ordre compte : le document part sur la
sortie standard **avant** que le code ne soit rendu, exactement comme
`validate-structure`. Un appelant qui reçoit un code non nul peut donc encore
lire ce qui n'allait pas.

## `validate-structure`

```json
{
  "schema": 1,
  "ok": false,
  "labs_checked": 87,
  "doc_urls_checked": false,
  "doc_urls_unreachable": [],
  "issues": [
    {
      "kind": "structure",
      "key": "struct_missing_file",
      "params": { "name": "test_functional.py" },
      "message": "Fichier manquant : test_functional.py",
      "lab": "labo-tordu",
      "path": "/home/…/labs/domaine/labo-tordu/challenge/tests/test_functional.py",
      "field": null
    }
  ],
  "counts": {
    "contract": 0, "catalog": 0, "unknown_key": 1, "structure": 1,
    "content": 1, "doc_url": 0, "metadata": 3, "stale_doc": 0
  }
}
```

| Champ | Type | Sens |
| --- | --- | --- |
| `ok` | booléen | le verdict, aligné sur le code de retour : `false` veut dire code 1 |
| `labs_checked` | entier | labs réellement découverts et validés |
| `doc_urls_checked` | booléen | `--check-urls` a-t-il été passé ; sans lui, `doc_url: 0` veut dire *non regardé*, pas *toutes vivantes* |
| `doc_urls_unreachable` | liste | les guides auxquels le réseau n'a pas répondu, après trois tentatives. **Ce ne sont pas des anomalies**, et ils n'entrent pas dans `ok` : voir plus bas |
| `issues` | liste | chaque anomalie, dans l'ordre où les contrôles sont joués |
| `counts` | objet | une entrée par famille, **toujours toutes**, y compris à zéro |

**`doc_urls_unreachable` est séparé de `issues`, et c'est tout l'intérêt.** Un
guide qui rend 404 est un défaut du lab : il entre dans `issues`, compte dans
`doc_url`, et fait échouer la commande. Un guide auquel le réseau n'a jamais
répondu n'est ni un défaut ni un succès : c'est un contrôle qui n'a pas pu
regarder. Il est rapporté, parce qu'une panne durable ne doit pas être
indistinguable d'un catalogue sain, mais il ne fait pas échouer la commande :
la structure d'un lab n'est pas fautive parce qu'un site tiers a coupé la
connexion. Chaque entrée porte `lab`, `url` et `key`.

La distinction a été payée. La CI d'un catalogue a échoué sur quatre guides
déclarés injoignables ; les quatre rendaient 200 depuis un poste, et une simple
relance du même commit est passée au vert. Un rouge auquel personne ne croit
apprend à relancer sans lire, et c'est ainsi qu'un vrai 404 finit par passer.

Chaque anomalie :

| Champ | Type | Sens |
| --- | --- | --- |
| `kind` | chaîne | la famille : `contract`, `catalog`, `unknown_key`, `structure`, `content`, `doc_url`, `metadata`, `stale_doc` |
| `key` | chaîne | **l'identité stable de la règle qui a parlé** : c'est là-dessus qu'on filtre, compte et compare |
| `params` | objet | les faits de cette règle, valeurs ramenées à des chaînes et des nombres |
| `message` | chaîne | la même chose dite à un humain, traduite |
| `lab` | chaîne ou null | l'identifiant du lab ; `null` pour les anomalies trouvées avant la découverte (`contract`, `catalog`, `unknown_key`) |
| `path` | chaîne ou null | chemin absolu du fichier en cause |
| `field` | chaîne ou null | le champ de métadonnée en cause, sur les anomalies `metadata` seulement |

`counts` porte toujours les huit familles. En omettre les vides laisserait un
tableau de bord incapable de distinguer une famille saine d'une famille que
cette version de l'outil ne connaît pas.

Quand le `meta.yml` lui-même est illisible, la validation s'arrête là : le
document garde la même forme, `labs_checked` vaut 0, et le code de retour est 1.
Ce fichier décrit tout le catalogue, donc chaque contrôle suivant ne serait plus
qu'une supposition.

## `support`

Le rapport anonymisé que `dsoxlab support` rend en Markdown, sous forme de
document. Ses clés de premier niveau sont `dsoxlab`, `python`, `systeme`,
`distribution`, `architecture`, `shell`, `outils`, `catalogue`, `etat` et
`journal`. C'est un dossier de diagnostic destiné à une issue, pas un état sur
lequel bâtir un tableau de bord : les chemins personnels et les adresses
publiques y sont remplacés avant l'affichage.

**Ces clés sont stables, et elles ne sont pas traduites.** Certaines sont
françaises (`systeme`, `catalogue`, `etat`, `labs_decouverts`, `hotes_declares`…)
parce que c'est ainsi qu'elles ont été publiées, et les renommer pour faire joli
casserait tous les consommateurs sans rien apporter. Elles ne suivent pas
`DSOXLAB_LANG`, et ne le suivront jamais : une clé est un identifiant, comme `key`
et `state` ailleurs dans cette page.

**Le rendu Markdown**, lui, est autre chose : depuis la 0.1.98 il s'écrit en
anglais quoi que dise `DSOXLAB_LANG` — titres de sections, libellés de lignes, et
les mots que dsoxlab fournit lui-même comme valeurs (`none` pour une valeur
absente, `present, version unreadable` pour un outil qui répond mal). Ce rapport
est *publié* : il se cherche mot pour mot, se compare entre machines aux locales
différentes, transporte déjà un journal anglais, et `--issue` le dépose dans un
formulaire dont les libellés sont anglais. Ce qui est publié ne suit pas la locale
de celui qui l'a produit — c'est le raisonnement qui a mis le journal en anglais
en 0.1.83.

---

## La règle d'évolution

**Un champ ajouté laisse `schema` où il est.** Un consommateur qui ignore les
champs qu'il ne connaît pas continue de fonctionner, et c'est pourquoi il faut
qu'il le fasse. Les données facultatives arrivent par ce chemin.

**Un champ qui change de sens, qui est renommé ou qui disparaît incrémente
`schema`.** De même pour le sens d'un jeton `state` ou `kind`, et pour la forme
d'un objet imbriqué. Un consommateur qui lit `schema` en premier peut alors
refuser de deviner.

Deux choses ne font explicitement **pas** partie du contrat, et ne doivent pas
être analysées :

- **le texte traduit** : `label`, `message`, `detail`, `notes`. Il suit
  `DSOXLAB_LANG` et est réécrit dès que la formulation s'améliore ;
- **la sortie brute d'un autre outil** : `check.output` est celle de pytest,
  telle quelle.

Deux choses en font partie, et s'oublient facilement :

- les **jetons stables** : `key`, `state`, `kind`, `status`, `cause`, ainsi que
  le `type` et la `session` du runtime. De nouvelles valeurs peuvent apparaître :
  traitez une valeur inconnue comme inconnue, pas comme une erreur ;
- les **codes de retour**, que `--json` ne change jamais.

Les règles vivent à côté du code, dans `src/dsoxlab/reporting/machine.py`, et
les tests qui les tiennent dans `tests/test_json_output.py` et
`tests_e2e/test_parcours.py`. Ces derniers lancent le binaire installé dans un
sous-processus et analysent sa sortie standard sans rien en retirer : c'est la
seule façon d'attraper un message qu'aurait imprimé autre chose que la CLI.
