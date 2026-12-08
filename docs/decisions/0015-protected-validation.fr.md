# ADR-0015 : la validation protégée, une évaluation serveur sur des observations locales

**Statut :** acceptée le 2026-12-08, en cours d'implémentation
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

Révisée le 2026-12-08 par le propriétaire du site : « On va pas valider chaque
envoi sur des vms. J'attends un système qui envoie des données clairs,
mesurables par une lambda. »

**1. Un catalogue dédié.** Les challenges vivent dans leur propre dépôt, qui
déclare `learning.protected: {protocol: dsoxlab-challenge/1}`. Les catalogues de
formation existants ne changent pas.

**2. `check` mesure, `evaluate` envoie.** Les tests du lab écrivent
`mesures.json` dans le répertoire de travail : des valeurs brutes, sans verdict.
`check` les joue et n'inscrit rien. `evaluate` montre le fichier, demande
l'accord, puis l'envoie. `submit` est refusé dans un catalogue protégé. `run` ne
parle à aucun serveur.

**3. Une collecte bornée.** Le lab nomme ce qui part (`collect:`). Le collecteur
`content` envoie un fichier nommé du répertoire de travail, jamais à travers un
lien symbolique, 64 Ko au plus. Le serveur n'envoie jamais de commande à
exécuter.

**4. Une seule adresse.** L'envoi va sur
`POST {learning.sync.api}/v1/challenges/{lab}/envois`, avec la session de
`dsoxlab login`. Le contrôle existant, qui lie la session à cette adresse,
s'applique sans changement.

**5. Le contrat.** L'enveloppe porte `schema`, `version`, `catalog`, `lab`,
`lab_digest`, `catalog_revision`, `operationId`, `collected_at`,
`engine_version` et `observations`. Après une coupure, les mêmes mesures
repartent avec le même `operationId`. La réponse porte `score`,
`criteria[{id, label, passed}]`, `conditions`, `tier`, `points`, `best` et
`rank`. Une collecte incomplète rend un 422 et ne compte pas.

**6. Le serveur note, et le résultat vit chez lui.** La grille, les valeurs
attendues, l'heure de réception et les points sont côté serveur. dsoxlab ne
calcule aucun score et n'écrit rien dans `.dsoxlab.db`. Le score partiel et
chaque critère sont rendus tout de suite. Le quota est de 6 envois par heure.

**Abandonné** par rapport à la version du 2026-12-04 : la tentative ouverte par
`run`, la variante tirée par le serveur, le verdict sans détail sur un échec, le
reçu signé, les mentions « déclaré » et « rejoué » et le rejeu des fichiers
livrés.

## Conséquences

- **La triche est possible et acceptée.** L'apprenant contrôle sa machine et
  peut écrire `mesures.json` à la main. Le serveur note ce qui est déclaré. La
  CLI le dit après chaque résultat. Il n'y a aucun prix.
- **Mesuré par un challenger le 2026-12-04**, sur le premier POC : avec une CLI
  modifiée, 2 fois 100/100 sur 2 essais sans rien faire. Cette limite reste.
- Les règles de notation ne sont pas dans le catalogue public. Les tests du lab
  montrent en revanche ce qui est mesuré.
- Le lab d'un challenge n'est publié qu'à son ouverture.
- Les labs classiques n'exigent aucune connexion.

## Ce qui l'inverserait

Un challenge qui porte un enjeu (prix, certification) : il devrait alors
s'exécuter côté serveur, avec une identité vérifiée.
