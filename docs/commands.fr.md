# Toutes les commandes dsoxlab

**Public :** tout le monde. Cette page est une référence, pas un tutoriel : les
trois guides ([apprenant](./learner.fr.md), [auteur de
catalogue](./catalog-author.fr.md), [formateur](./trainer.fr.md)) disent quand
se servir de quoi.

**Langue :** [English](./commands.md) · [Français](./commands.fr.md)

La table ci-dessous est **produite par la CLI elle-même** via
`scripts/generer-doc.py`, et un test échoue dès qu'elle dérive. L'éditer à la
main ne sert à rien : la prochaine exécution l'écrase.

Pour les options d'une commande, `dsoxlab <commande> --help`. Pour le guide
complet de la plateforme dans le terminal, `dsoxlab fullhelp`.

<!-- BEGIN COMMANDES : généré par scripts/generer-doc.py, ne pas éditer -->

| Commande | Rôle |
| --- | --- |
| `dsoxlab catalog add` | Installe un catalogue par son nom ou par l'URL de son dépôt. |
| `dsoxlab catalog list` | Liste les catalogues connus et ceux qui sont installés. |
| `dsoxlab catalog remove` | Retire un catalogue installé. |
| `dsoxlab catalog update` | Met à jour un catalogue installé (tous, si aucun n'est nommé). |
| `dsoxlab catalog use` | Choisit le catalogue actif, celui qu'on utilise hors de son répertoire. |
| `dsoxlab challenge` | Affiche la mission du challenge (challenge/README.md). |
| `dsoxlab check` | Exécute les tests, calcule le score (hints déduits) et enregistre le résultat. |
| `dsoxlab clean` | Supprime toutes les ressources créées par le lab. |
| `dsoxlab completion install` | Installe l'auto-complétion pour le shell courant (zsh, bash). |
| `dsoxlab completion show` | Imprime le script de complétion sur la sortie standard, sans rien écrire. |
| `dsoxlab config get` | Lit une préférence effective. |
| `dsoxlab config reset` | Retire une préférence enregistrée. |
| `dsoxlab config set` | Modifie une préférence utilisateur prise en charge. |
| `dsoxlab config show` | Affiche les préférences effectives et leur provenance. |
| `dsoxlab course` | Affiche tout le cours ; --section, --next ou --prev en servent une section à la fois. |
| `dsoxlab demo` | Installe un catalogue de démonstration et joue un premier lab, sans rien cloner ni provisionner. |
| `dsoxlab destroy` | Détruit l'infrastructure du lab (terraform destroy), machines restées hors du state comprises. |
| `dsoxlab doctor` | Diagnostique l'environnement (runtimes, outils, labs détectés). |
| `dsoxlab export` | Exporter tous les résultats en un document JSON, pour les relire ailleurs |
| `dsoxlab fullhelp` | Affiche le guide complet de la plateforme (concepts, workflow, commandes). |
| `dsoxlab guide` | Affiche l'URL du guide en ligne du lab. |
| `dsoxlab hint` | Affiche le prochain indice du challenge (son coût réduit le maximum de points atteignable). |
| `dsoxlab infra origin` | D'où vient une ressource provisionnée : quel catalogue, et depuis quel répertoire. Lecture seule. |
| `dsoxlab infra pause` | Gèle les machines du catalogue : le CPU est rendu, la mémoire reste occupée. |
| `dsoxlab infra resources` | Les machines et conteneurs que dsoxlab fait tourner sur ce poste, leur état et leur mémoire. Lecture seule. |
| `dsoxlab infra start` | Relance les machines arrêtées du catalogue, et reprend celles qui sont gelées. |
| `dsoxlab infra status` | Vérifie la connectivité SSH des hôtes déclarés dans meta.yml, et nomme la cause quand l'un reste muet. |
| `dsoxlab infra stop` | Arrête proprement les machines du catalogue, sans les détruire : disques gardés, mémoire rendue. |
| `dsoxlab install` | Déprécié : utilise « dsoxlab completion install ». Installe l'auto-complétion. |
| `dsoxlab instructor audit` | Ce qu'un apprenant ne trouvera pas tout seul dans ce catalogue. |
| `dsoxlab instructor bootstrap` | Génère la clé SSH du lab (si absente) et vérifie que terraform/ansible-runner sont installés. |
| `dsoxlab list-labs` | Liste tous les labs disponibles (filtrés par contexte actif si défini). |
| `dsoxlab login` | Se connecter au portail que ce catalogue déclare, pour pouvoir y envoyer ses preuves |
| `dsoxlab logout` | Oublier la session locale de ce portail |
| `dsoxlab logs list` | Liste les traces Ansible conservées. |
| `dsoxlab logs show` | Lit une trace Ansible locale. |
| `dsoxlab new catalog` | Crée un catalogue vide mais complet : meta.yml, labs/, ssh/, conftest.py, workflows de CI et de release, pre-commit, gouvernance et ses propres tests. |
| `dsoxlab new lab` | Crée un lab conforme, découvert dès le prochain list-labs. |
| `dsoxlab next` | Recommande le prochain lab ou challenge à compléter dans le contexte actif. |
| `dsoxlab progress` | Affiche la progression par bloc (labs complétés, score moyen, challenges et capstones). |
| `dsoxlab provision` | Provisionne l'infrastructure du lab (terraform apply sur le provider courant). |
| `dsoxlab push` | Envoyer ses tentatives enregistrées vers son compte, fusionnées avec ce qu'il porte déjà |
| `dsoxlab reset` | Remet le lab à l'état initial (clean + redémarrage). |
| `dsoxlab resume` | Reprend le dernier lab préparé sans rejouer sa préparation. |
| `dsoxlab run` | Prépare et démarre l'environnement du lab. |
| `dsoxlab scores` | Affiche l'historique des scores enregistrés. |
| `dsoxlab show` | Affiche le détail et le statut d'un lab. |
| `dsoxlab ssh` | Ouvre une session SSH interactive sur un hôte du lab. |
| `dsoxlab start` | Jouer un lab de bout en bout : contexte, prérequis, infrastructure si besoin, puis la session. Chaque étape est annoncée avec la commande unique qui la rejoue seule. |
| `dsoxlab status` | Où en est le lab actif : non commencé, prêt, en cours, tenté, validé. |
| `dsoxlab submit` | Soumission finale : lance les tests, enregistre le score, puis tapez 'exit' pour quitter la session. |
| `dsoxlab support` | Produit un rapport de diagnostic anonymisé, à coller dans une issue. |
| `dsoxlab tui` | Ouvre l’espace de formation interactif (catalogues, labs et compte). Bêta. |
| `dsoxlab use` | Définit le contexte actif (section et/ou niveau par défaut). Utilisez --reset pour l'effacer. |
| `dsoxlab validate-structure` | Vérifie la structure et les métadonnées de tous les labs. |
| `dsoxlab vm create` | Crée une VM et rend la main quand elle répond en SSH. Aucun fichier à écrire. |
| `dsoxlab vm destroy` | Détruit une VM et tout ce qui a été créé pour elle. |
| `dsoxlab vm list` | Les VM créées par vm create, avec leur taille et leur adresse. |
| `dsoxlab vm ssh` | Ouvre une session SSH sur une VM. |

<!-- END COMMANDES -->

## Les codes de sortie

Tous les codes que rend la CLI, ce qu'ils signifient et le geste qu'ils
appellent vivent sur [leur propre page](./exit-codes.fr.md), tenue en accord
avec `src/dsoxlab/exit_codes.py` par un test. La table ci-dessous en est un
extrait, pas la liste complète : un script décide sur la page, pas sur cet
extrait.

| Code | Sens |
| --- | --- |
| `1` | La commande s'est exécutée, et la réponse est non : un test qui échoue, un identifiant de lab inconnu |
| `2` | La commande n'a pas pu s'exécuter : pas d'infrastructure, une fixture absente. Quelque chose est à préparer, et le message dit quoi |
| `5` | `provision` a trouvé des machines qu'un provisioning en échec a laissées hors du state Terraform. Le message nomme la commande qui les retire |
| `6` | `destroy` n'a pas pu retirer ces machines |
| `7` | Une autre commande dsoxlab tient déjà le verrou d'écriture de ce catalogue. Le message la nomme — le seul code qui vaille une nouvelle tentative |
| `8` | `provision` a renoncé à attendre des hôtes qui ne répondaient pas : l'infrastructure existe, mais elle n'est pas utilisable en l'état |
| `9` / `10` | `doctor --strict` : un contrôle requis a échoué, ou n'a pas pu être mesuré. Le premier se répare, le second se remesure |
| `11` | `provision` a joué le socle du catalogue (`infra.bootstrap`) et il a échoué, ou il est déclaré et introuvable ; `provision --bootstrap` le rejoue |
| `130` | La commande a été interrompue (Ctrl-C), et dit comment reprendre |

Chacun existe pour la même raison : un échec qui ne se dit pas est pire qu'un
échec. `destroy` sortait en succès en laissant des machines debout.

## Options globales

`--verbose` / `-v` (répétable), `--debug` (équivalent à `-vv`) et `--version`,
toutes avant la commande. Quelle que soit la verbosité, le journal complet est
écrit dans `~/.local/state/dsoxlab/dsoxlab.log`, et jamais sur la sortie
standard : `--json` reste lisible par un programme même en mode bavard.
