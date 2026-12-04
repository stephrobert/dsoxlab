# ADR-0015 : la validation protégée, une évaluation serveur sur des observations locales

**Statut :** proposée (POC, pas encore implémentée)
**Date :** 2026-12-04 (0.11.7, issue #424)

**Langue :** [English](./0015-protected-validation.md) · [Français](./0015-protected-validation.fr.md)

## Contexte

`check` lance les tests pytest du catalogue sur le poste de l'apprenant. Le mode
`feedback: verdict` masque les messages à l'affichage, mais le code des tests
reste lisible dans le dépôt public. Pour une épreuve, cela veut dire que le
barème et une partie des réponses se lisent avant de commencer. L'issue #424
demande un mode protégé facultatif : les environnements et la collecte restent
locaux, mais les règles et les valeurs attendues ne quittent jamais le serveur.

Ce mode **sera fait**, et il vivra dans **un catalogue dédié**, conçu pour lui
et sans lien avec les catalogues de formation existants. Ce sont deux décisions
du propriétaire du projet. Cette fiche dit comment, et ce que le mode ne protège
pas.

Les mesures qui suivent portent sur les catalogues existants. Elles ne disent
pas ce qu'il faut y changer : rien n'y change. Elles montrent ce qui fuit quand
une épreuve n'a pas été conçue pour être protégée, donc ce que le catalogue
dédié doit éviter dès sa conception.

Mesures du 2026-12-04, sur les catalogues présents sur la machine de
référence (copies de travail exclues) :

- **119 épreuves** (`challenge` : 79, `capstone` : 40) sur 812 labs. Toutes ont
  un `setup.yaml` ou des fixtures ; 100 ont un `setup.yaml`.
- **Le `setup.yaml` dévoile souvent la panne.** Dans `l3-service-diagnose`, il
  retire le répertoire de configuration du service ; dans
  `cka-troubleshoot-networking`, il retire le fichier CNI du worker. Ce fichier
  s'exécute forcément sur le poste : des règles cachées sur un serveur ne le
  rendent pas illisible.
- **Le tirage au sort existe déjà** dans 34 épreuves, et 14 ont des tests qui
  relisent la valeur tirée. Mais cette valeur est écrite sur la machine de lab,
  où l'apprenant peut la lire.
- **Les commandes de résolution sont rares** dans les messages des épreuves :
  5 sur 119 (comptage par motif, donc minorant).
- **Les trois cas imposés par l'issue sont des labs guidés** (`lab_type: lab`) :
  `l1-permissions-ugo`, `l3-service-diagnose`, `cka-troubleshoot-networking`.
  Ils servent de modèles : le POC en écrit trois épreuves neuves dans le
  catalogue dédié, sans modifier les labs d'origine.
- **Le portail est une fonction Lambda Node.js 22**, arm64, 256 Mo, délai de
  10 secondes.
- **Banc d'évaluation** sur ces trois cas, 5 états chacun (initial, partiel,
  réussi, alternative valide, collecte ratée), 16 critères : aucun désaccord sur
  les 15 états entre une évaluation déclarative, OPA et CEL.

| Évaluateur | Version mesurée | Temps par évaluation | Poids |
| --- | --- | --- | --- |
| Règles déclaratives (Python) | Python 3.12 | 5 µs par cas | une vingtaine de lignes |
| CEL | cel-go v0.30.0 (dernière : v0.32.0) | 13 µs par cas | binaire de 15 Mo, pas de version JavaScript officielle |
| OPA en serveur | 1.21.1 (dernière : 1.23.0) | 0,5 ms, p99 1,6 ms | binaire de 64 Mo, 49 Mo de mémoire |
| OPA, un processus par appel | 1.21.1 | 11 à 15 ms | idem |

## Décision

**0. Un catalogue dédié, `challenge-devops`.** Les épreuves protégées vivent
dans leur propre dépôt, conçu pour ce mode : énoncés écrits en intentions, `setup.yaml`
paramétré, collecteurs déclarés. Le mode se déclare au niveau du catalogue
(`meta.yml`), pas lab par lab. Les catalogues de formation existants ne sont ni
convertis ni modifiés, et leurs labs restent validés en local comme aujourd'hui.

**1. Un mode demandé explicitement.** `check`, `submit` et `push` ne changent
pas et n'envoient rien de plus. La validation
protégée passe par une demande explicite (commande ou option, à fixer à
l'étape suivante). Elle exige une session `dsoxlab login`. Avant tout envoi,
elle affiche la liste des données collectées et demande le consentement. Elle
ne retombe jamais en silence sur une validation locale présentée comme
équivalente. Consentir à l'évaluation n'est pas consentir au classement public.

**2. Le serveur tire la variante, le `setup.yaml` l'applique.** À l'ouverture
d'une tentative, le serveur rend un `attempt_id`, une variante et ses valeurs.
Il garde la réponse attendue. Le `setup.yaml` reçoit ces valeurs en variables :
le dépôt public ne contient plus que la liste des variantes possibles, pas celle
qui est jouée. Ce qui est tiré arrive en clair sur la machine de lab : le
`setup.yaml` du pilote l'écrit dans `MISSION.txt`, c'est l'énoncé. Seule la
réponse attendue reste sur le serveur.

**3. L'énoncé donne l'intention, pas la valeur.** Par exemple « ce fichier doit
rester privé à son propriétaire » au lieu de « mode 0600 ». Le serveur tire
quel fichier reçoit quelle règle.

**4. Des collecteurs génériques, larges et bornés.** Quatre familles pour le
POC : arbre de fichiers (type, propriétaire, groupe, mode, contenu borné), unité
systemd (toutes ses propriétés d'état), objets Kubernetes d'un namespace,
fichiers de réponse clé-valeur. Un collecteur ne nomme jamais plus que ce que
l'énoncé nomme : il lit tout le répertoire de travail, ou toutes les propriétés
d'une unité citée, plutôt que le seul chemin qui serait la réponse. Les valeurs
fixées par le catalogue (une plage d'adresses du cluster, par exemple) restent
au serveur et ne sont pas collectées. Aucun collecteur ne lit l'environnement,
les secrets, les jetons ni un fichier arbitraire du poste. Le serveur n'envoie
jamais de commande à exécuter.

**5. Le contrat d'observations.** Il reprend ce que `src/dsoxlab/sync/` porte
déjà : la session PKCE liée au portail, le transport borné sans redirection,
l'`operationId` rejouable sans double effet, et les identifiants d'une tentative
(`attempt_id`, `lab_digest`, `catalog_revision`).

| Champ | Rôle |
| --- | --- |
| `schema`, `version` | `dsoxlab-observations`, `1` |
| `catalog`, `lab`, `lab_digest`, `catalog_revision` | refus si les règles du serveur ne correspondent pas à cette version du lab |
| `attempt_id` | émis par le serveur à l'ouverture, usage unique |
| `operationId` | rejeu après une coupure, sans seconde évaluation |
| `collected_at`, `engine_version` | diagnostic |
| `observations.<id>` | `kind`, puis des champs typés, ou `error` si la collecte a échoué |

La réponse du serveur porte `verdict`, `score`, `criteria[{id, state}]` et un
reçu signé (compte, lab, `lab_digest`, `attempt_id`). Les états de critère sont
ceux que dsoxlab connaît déjà : `satisfied`, `unsatisfied`, `not_evaluated`,
`skipped`. **Une observation absente ou en `error` rend `not_evaluated`, jamais
`unsatisfied`** : une collecte ratée n'est pas un échec de l'apprenant.

**6. Une évaluation déclarative.** Chaque critère est une liste de conditions
sur les observations, avec six opérateurs : égal, appartient à une liste, égal
à une valeur tirée, appartient à une liste tirée, égal à une autre observation,
commence par. Ils ont suffi aux trois cas. Ces règles se réécrivent mécaniquement en Rego : OPA reste une
voie de sortie si un cas l'exige.

Écartés :

- **OPA tout de suite** : dans une Lambda Node.js, il demande un second
  processus ou une compilation WASM, pour des règles qui ne sont que des
  égalités. Aucun gain mesuré sur les trois cas.
- **CEL** : pas d'implémentation JavaScript officielle pour le portail actuel.
- **Compilation native, chiffrement des tests avec la clé livrée au client,
  DRM** : le propriétaire du poste garde la main sur le processus et sur les
  clés. Hors périmètre de l'issue.

**7. Un retour minimal, et rien sur un échec.** Une épreuve réussie rend son
score et ses critères. Une épreuve échouée ne rend que le verdict et le seuil :
ni score, ni critère. Un score ou un état par critère ferait de chaque échec une
sonde. Jamais de valeur attendue, jamais de message d'auteur. Une collecte
incomplète (`error`, `truncated`) rend un 422 qui nomme l'observation manquante,
pas un critère, et laisse la tentative ouverte.

**8. Contre la devinette par essais : une variante qui change la réponse, et un
plafond de tentatives.** Le serveur génère la variante à chaque tentative : il
tire les exigences (qui lit, qui écrit, qui exécute) et les noms, et garde la
réponse qui en découle. Une réponse apprise sur une tentative ne vaut pas pour
la suivante. Le nombre de tentatives est plafonné par compte et par épreuve sur
une fenêtre glissante (10 par heure dans le POC), au-delà un 429 donne l'attente.
Toutes les ouvertures comptent, abandonnées comprises.
Une seule tentative est ouverte à la fois : en ouvrir une abandonne la
précédente, et une tentative vit 30 minutes. Sinon on ouvre plusieurs tentatives
et on joue la variante la plus facile. Changer seulement les noms ne suffit pas :
c'est ce que le challenger a cassé.

**9. Le résultat vit sur le serveur, et seulement là.** Pour une épreuve
protégée, `evaluate` n'écrit rien dans la base locale `.dsoxlab.db` : le serveur
a calculé le résultat et le garde (tentative, verdict, reçu). Une ligne locale
serait une copie falsifiable (le premier challenger en a écrit une à la main que
`scores` affichait comme vraie), et la renvoyer au portail par `push` serait
circulaire, puisque le portail l'a déjà. Le reçu reste affiché à la fin
d'`evaluate`, et le serveur garde une route qui vérifie un reçu contre sa base.
Les catalogues ordinaires ne changent pas : `check` et `submit` y écrivent dans
`.dsoxlab.db` comme avant. Seul reste en local, hors SQLite, l'identifiant de la
tentative ouverte (`tentative-protegee.json`), retiré après l'évaluation.

**10. Chaque résultat dit d'où il vient : « déclaré » ou « rejoué ».**
« Déclaré » : le serveur a noté les observations envoyées par la CLI, sans rien
relancer. C'est le cas de toutes les épreuves du POC. « Rejoué » : le serveur a
relancé lui-même le fichier livré (point 12). La mention est portée par la
réponse d'évaluation et par le reçu signé (`evidence: declared | replayed`), et
le site l'affiche à côté de chaque réussite. Une réponse sans mention lisible
vaut « déclaré » : on ne promet jamais plus que ce qui a été vérifié. Le
classement ne tient pas compte de la vitesse ni du nombre d'essais, que les
comptes multiples faussent par construction, et il est figé à la publication du
corrigé. Aucun prix.

**11. Une épreuve classée livre un fichier.** Pour compter dans le classement,
une épreuve fait produire un fichier : `compose.yaml`, Dockerfile, manifeste,
playbook, configuration Terraform. Le moteur l'envoie comme un fichier déclaré
dans `collect:`, contenu borné, montré avant l'accord : il ne sait pas ce
qu'est Compose. Envoyer le fichier que l'apprenant a écrit pour l'épreuve n'est
pas de la sur-collecte ; envoyer ses journaux ou son historique en serait. Les
épreuves dont le résultat est l'état d'une machine restent possibles, mais
plafonnent à « déclaré » et ne sont pas classées.

**12. Le rejeu : d'abord à la main, puis automatique.** Le serveur lance le
fichier livré dans un environnement neuf, sans secret, à durée limitée, avec
des valeurs que l'apprenant n'a jamais vues, et fait lui-même les contrôles.
Avant tout rejeu, le fichier est filtré par une liste d'autorisation (images
permises ; refus de `privileged`, des montages de chemins de l'hôte, de
`network_mode: host`) : on autorise par liste, on n'interdit pas par liste. Au
départ, le propriétaire du site rejoue à la main les fichiers des dix premiers
de chaque défi avant de publier le classement, et l'annonce : « tout résultat
classé peut être rejoué ». Le rejeu automatique (une machine jetable par
évaluation, par exemple AWS CodeBuild) ne vient que lorsque le volume le
justifie et que le lanceur a été éprouvé contre un fichier hostile. La version
de l'outil rejoué est épinglée et écrite dans l'énoncé. Un fichier réussi chez
l'apprenant mais échoué au rejeu s'affiche « à revoir », jamais « triche ».

**Mesuré par un challenger le 2026-12-04**, sur le POC local et sans accès au
serveur. Le premier passage a retrouvé toutes les règles en 126 s, par force
brute (2 712 tentatives par minute, état rendu par critère, trois variantes qui
ne changeaient que les noms), et obtenu 100/100 sans travail. Il a aussi écrit à
la main une note « serveur » que `scores` affichait comme vraie. Ce qui a tenu :
rejeu, envois concurrents (1 accepté sur 20), jetons, refus de version, bornes,
collecte sans suivi des liens. Les points 7 à 9 en sont la correction.

Le second passage, sur la version corrigée, a confirmé la force brute bloquée,
le quota tenu (20 ouvertures simultanées : 5 acceptées, 15 refusées), la
validation stricte et les reçus retouchés refusés. **Avec une CLI modifiée, il
a obtenu 2 fois 100/100 sur 2 essais sans rien faire** : la CLI affichait la
variante reçue, puis fabriquait les observations depuis une table de 7 lignes
(exigence → mode) écrite de tête. C'est la limite « état observé authentique :
non garanti », mesurée. Pour une épreuve dont la réponse tient dans une petite
table, le mode protégé prouve que la personne connaissait la réponse, pas
qu'elle a fait le travail.

**La parade retenue** (étude de Fable puis décision du propriétaire du site,
2026-12-04) : les points 10 à 12. Seul le rejeu par le serveur d'un fichier qui
marche rend la CLI modifiée inutile. Il ne règle pas la copie d'une solution.

## Conséquences

- **Ce que le mode garantit, et ce qu'il ne garantit pas** (arbitrage du
  propriétaire du site, 2026-12-04) :
  - **règles confidentielles : oui.** Elles restent sur le serveur, comme
    données versionnées dans un stockage privé, jamais dans le catalogue ;
  - **verdict authentique : oui.** Le reçu est signé par le serveur, et il porte
    l'horodatage serveur de l'évaluation ;
  - **fichier rejoué : oui**, pour les épreuves qui livrent un fichier et dont le
    résultat porte la mention « rejoué » : le serveur a lancé ce fichier lui-même,
    dans un environnement neuf. Ni que la personne l'a écrit elle-même (une
    solution copiée passe le rejeu), ni un classement juste (comptes multiples et
    partage restent possibles) : le classement est un tableau de réussites, pas un
    concours ;
  - **état observé authentique : non garanti** pour un résultat « déclaré ».
    L'apprenant contrôle sa machine
    et peut modifier la CLI. Le reçu prouve que le serveur a évalué les
    observations reçues, **pas que le challenge est résolu**. Un secret injecté
    dans l'environnement n'est pas présenté comme une garantie.
- **Ce que le mode ne protège pas**, à écrire dans l'aide et sur le reçu :
  - la variante tirée reste lisible pour qui intercepte les valeurs reçues par
    le `setup.yaml` : le coût passe de « lire un fichier » à « instrumenter
    l'outil » ;
  - la panne elle-même reste sur la machine de lab : c'est l'exercice ;
  - les observations sont falsifiables par le propriétaire du poste : le reçu
    prouve que le serveur a évalué, pas que le travail est fait ;
  - quand l'énoncé donne la réponse (le cas de `l1-permissions-ugo` dans le
    catalogue Linux), le mode ne cache que le barème : c'est pourquoi les
    énoncés du catalogue dédié s'écrivent en intentions.
  Ce n'est ni une certification ni une garantie anti-triche. Le jour où un défi
  porte un enjeu, il doit s'exécuter entièrement côté serveur, avec une
  identité vérifiée.
- **Une double maintenance** : règles privées d'un côté, tests publics de
  l'autre. Elle se réduit en générant les règles depuis une seule source, et par
  une CI bloquante qui rejoue chaque état dans les deux moteurs. Le banc a déjà
  trouvé une dérive : `is_enabled` de testinfra accepte plus d'états que la
  seule valeur `enabled`.
- **Côté dsoxlab** : un paquet de collecteurs, une déclaration du mode dans le
  `meta.yml` et des collecteurs dans le `lab.yaml` (à concevoir sans casser le
  contrat v1 : un catalogue existant qui ne les déclare pas se comporte
  exactement comme aujourd'hui), deux appels au portail (ouvrir une tentative,
  évaluer), aucune écriture dans la base locale, et la transmission des valeurs
  tirées au `setup.yaml`.
- **Côté catalogue** : un nouveau dépôt, avec ses épreuves écrites pour ce mode
  dès le départ. Aucun catalogue existant n'est touché.
- **Côté portail** : deux routes, une table des tentatives, la signature du
  reçu, des quotas, et les règles dans un dépôt privé dont la CI compare les
  identifiants de critères et le `lab_digest` au catalogue public.
- **Le lanceur de rejeu** est propre à une famille d'épreuves (Compose,
  Terraform…), pas à une épreuve : c'est un écart assumé à « aucun code par
  challenge ». Restent à mesurer avant de l'automatiser : la durée et le prix
  réels d'un rejeu, sa résistance à un fichier hostile, le taux de faux échecs
  (architecture, version de l'outil), et si les six opérateurs suffisent pour
  des règles sur le contenu d'un `compose.yaml`.
- **Le mode hors ligne reste entier.** Les labs classiques n'exigent aucune
  connexion.

## Ce qui l'inverserait

- **Les six opérateurs ne suffisent pas** à une épreuve réelle : passer à OPA,
  compilé en WASM pour le portail, à partir des règles déjà écrites.
- **La double maintenance coûte plus que ce qu'elle protège** une fois mesurée
  sur les trois cas du POC : revenir aux seuls tirages locaux et au retour
  minimal de `feedback: verdict`.
- **La sur-collecte devient nécessaire** (au-delà du fichier livré, point 11)
  pour qu'un collecteur ne désigne pas la
  réponse : le mode n'est alors plus compatible avec la minimisation des
  données, et il faut le restreindre aux runtimes `vm`.
