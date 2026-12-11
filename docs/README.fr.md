# Documentation de dsoxlab

**Public :** cette page est un aiguillage, et n'appartient à personne en
particulier. Toutes les autres nomment leur lecteur dès leurs premières lignes,
parce qu'un document qui répond à trois publics à la fois n'en sert aucun.

**Langue :** [English](./README.md) · [Français](./README.fr.md)

`dsoxlab` transforme des exercices déclaratifs en environnements de lab
reproductibles, exécutables et vérifiables. Le [README du dépôt](../README.fr.md)
dit ce que c'est en trente secondes ; ces pages disent comment cela fonctionne.

---

## Les trois portes

| Page | Pour vous si… |
| --- | --- |
| **[Pour l'apprenant](./learner.fr.md)** | Vous installez dsoxlab, jouez des labs et voulez comprendre votre note |
| **[Pour l'auteur de catalogue](./catalog-author.fr.md)** | Vous écrivez des labs dans votre propre dépôt |
| **[Pour le formateur](./trainer.fr.md)** | Vous montez les machines et les providers dont les labs ont besoin |

Il existe une quatrième porte pour qui préfère ne rien installer :
**[l'appliance](./appliance.fr.md)**, une machine virtuelle prête à jouer, pour
Windows. dsoxlab ne fonctionne pas sous macOS pour le moment : ni l'outil, ni
l'appliance.

## Références

| Page | Contenu |
| --- | --- |
| [Le contrat v1](./contract-v1.fr.md) | `meta.yml` et `lab.yaml`, champ par champ, avec ce que la v1 garantit |
| [Référence des commandes](./commands.fr.md) | Toutes les commandes, produites par la CLI elle-même |
| [Où dsoxlab écrit](./files.fr.md) | Chaque fichier que dsoxlab crée, et les variables d'environnement qu'il lit |
| [L'infrastructure sans labs](./infra-only.fr.md) | Se servir de dsoxlab comme fournisseur de VM jetables, sans écrire le moindre exercice |
| [La sortie machine](./machine-output.fr.md) | Ce que rend `--json`, champ par champ, et ce sur quoi on peut bâtir |
| [Les codes de sortie](./exit-codes.fr.md) | Chaque code que la CLI rend, ce qu'il signifie et le geste qu'il appelle |
| [Le modèle de menace](./security.fr.md) | Où passe la frontière de confiance, ce que le moteur refuse de faire, et ce dont il ne protège pas |
| [Les invariants du projet](./design-principles.fr.md) | Les invariants, chacun avec l'incident qui l'a révélé et le test qui le tient — et ce que le projet promet à qui l'intègre |
| [Les décisions d'architecture](./decisions/README.fr.md) | Pourquoi chaque choix durable a été fait : son contexte, ce qui a été écarté, ce qu'il coûte et ce qui l'inverserait |
| [La marque](./brand.fr.md) | Nom, logo et conditions d'usage |
| [Enregistrer les démos](./recording-demos.fr.md) | Refaire la démo du README et les captures de l'espace de formation avec vhs : clics, positions, vérification des images |

Les contributeurs ont [CONTRIBUTING.fr.md](../CONTRIBUTING.fr.md) : installation,
contrôles de qualité, carte de l'architecture et conventions de commit.

---

## Deux habitudes qui valent d'être reprises

**Rien n'est écrit deux fois ici.** La table des commandes est produite par la
CLI, et les emplacements de fichiers sont confrontés au code par
`tests/test_documentation_synchrone.py`, qui les dérive en appelant les mêmes
fonctions que la CLI appelle. Les deux contrôles existent parce que les deux
avaient déjà dérivé : la table décrivait un `cleanup.sh` que le contrat
interdit, et la section « Persistence » désignait une base de données qui n'a
jamais existé.

**Ces pages sont du Markdown dans le dépôt, délibérément.** Aucun générateur de
site n'est installé ici : la documentation se lit là où elle s'écrit, se
versionne avec le code qu'elle décrit, et se relit dans la même pull request.
