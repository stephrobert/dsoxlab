## Bienvenue dans DSOXLab

DSOXLab est l'outil qui fait tourner les labs des formations de
stephane-robert.info : Linux, Ansible, Kubernetes, Terraform, conteneurs et
d'autres. Un lab, c'est un exercice pratique sur un vrai système : votre propre
machine, ou une machine virtuelle que DSOXLab prépare pour vous.

Vous êtes dans l'**espace de formation**. Il réunit, dans une seule fenêtre de
terminal, le cours du lab, un terminal pour travailler et la validation de
votre travail.

## Ce que vous y gagnez

- **Pratiquer, pas seulement lire.** Chaque notion du cours se fait dans un
  vrai terminal.
- **Savoir où vous en êtes.** La validation vous dit ce qui est réussi et ce
  qui manque.
- **Être jugé sur le résultat.** Les tests regardent l'état du système, pas les
  commandes tapées. Une autre méthode qui arrive au même résultat est acceptée.
- **Recommencer sans risque.** Un lab se remet à zéro autant de fois que vous
  voulez.

## Comment se déroule un lab

Chaque lab suit les mêmes étapes :

1. **Le cours** vous montre les gestes, avec des exercices à faire dans le
   terminal.
2. **Le challenge** vous donne une mission à réussir seul, avec ce que vous
   venez d'apprendre.
3. **La validation** lance des tests sur votre machine et vous donne une note.

La note part de 100 points. Un indice vous débloque, mais coûte quelques
points. Vous pouvez valider autant de fois que vous voulez.

## Démarrer

Dans un terminal, tapez :

```text
dsoxlab tui
```

L'espace de formation s'ouvre sur six onglets :

| Onglet | À quoi il sert |
|---|---|
| `1` Catalogues | choisir une formation : `i` l'installe, `a` l'active, `u` la met à jour. Si elle propose plusieurs providers, `m` choisit celui où tournent ses machines |
| `2` Labs | les labs de la formation active : `s` lance un lab, `r` reprend le lab en cours, `v` le soumet, `z` le remet à zéro, `x` le nettoie |
| `3` Recherche | chercher un lab dans tous les catalogues installés, avec `/` |
| `4` Paramètres | vos préférences, dont la langue. `Entrée` modifie la valeur : `↑` `↓` la choisit quand la liste est fermée |
| `5` Journaux | les traces des préparations de machines, utiles en cas de souci |
| `6` Ressources | l'état du poste en jauges (CPU, mémoire, charge, disques), puis les machines et conteneurs que dsoxlab y fait tourner, tous catalogues confondus. `↑` `↓` choisit une ressource, `a` l'arrête, `p` la met en pause, `s` la démarre, `d` la détruit après confirmation. `R` actualise, `Esc` ferme |

Choisissez un lab avec les flèches, puis `s`. Le lab s'ouvre dans un nouvel
onglet. `Alt+q` vous ramène à l'espace de formation, et le lab reste ouvert.

Vous pouvez aussi ouvrir un seul lab depuis la ligne de commande :
`dsoxlab start <lab> --immersive`.

## L'écran d'un lab

```text
┌─ En-tête : le lab ouvert ──────────────────────────── ? Aide ─┐
├─ Cours ─────────────────────┬─ v Coller   s Scinder ──────────┤
│ 1 Cours  2 Challenge  3 Rés.│ Terminal local                  │
│ 4 Valider  g  h  ?          │ $ _                             │
│                             │                                 │
│ Le texte du cours, avec     │ Le terminal où vous tapez       │
│ ses blocs de commandes.     │ vos commandes.                  │
│                             │                                 │
├─────────────────────────────┴─────────────────────────────────┤
│ Barre du bas : les touches utiles                             │
└───────────────────────────────────────────────────────────────┘
```

- **En haut**, le nom du lab et le bouton d'aide.
- **À gauche**, trois vues : `1` le cours, `2` le challenge, `3` vos résultats.
- **À droite**, le terminal de travail. Pour un lab sur machine virtuelle, il
  est déjà connecté à cette machine.
- **En bas**, les touches qui servent le plus.

## Votre premier lab, pas à pas

1. **Lisez le cours** (`1`). Faites les exercices dans le terminal, à droite.
   Le cours vous dit quoi taper et quoi regarder dans la sortie.
2. **Lisez le challenge** (`2`). Il dit ce qu'il faut obtenir, sans vous donner
   les commandes.
3. **Travaillez dans le terminal.** Vous pouvez scinder le terminal pour avoir
   un éditeur en haut et vos commandes en bas.
4. **Validez** avec `4`. Les tests tournent, puis la vue Résultats s'affiche.
5. **Lisez vos résultats** (`3`). Chaque critère est réussi ou non. Corrigez ce
   qui manque, puis validez à nouveau.
6. **Bloqué ?** `h` propose un indice. Son coût s'affiche avant que vous
   acceptiez.

## Copier et coller du code

Dans le cours, chaque bloc de commandes porte deux boutons de couleur :

```text
╭─ bash ────────────────────────── copier  coller ─╮
│ ls -l /etc                                       │
╰──────────────────────────────────────────────────╯
```

| Geste | Effet |
|---|---|
| bouton **copier** | copie tout le bloc dans le presse-papiers |
| bouton **coller** | envoie le bloc dans le terminal |
| clic sur une ligne de code | copie cette ligne |
| glisser sur plusieurs lignes | copie ces lignes |
| `v`, ou **Coller le code copié** au-dessus du terminal | envoie le code copié dans le terminal |

Dans le terminal, sélectionnez du texte à la souris : il est copié. Pour le
coller, utilisez **Ctrl+Maj+V**, ou **Maj+clic droit**. Le simple clic droit ne
colle pas : l'espace de formation utilise la souris.

Trois choses à savoir :

- **Le texte arrive dans le panneau sous la souris.** Pointez le terminal avant
  de coller.
- **Un texte de plusieurs lignes** n'est pas envoyé directement : il part dans
  le presse-papiers, et vous le collez avec Ctrl+Maj+V.
- **Copier n'est pas apprendre.** Les cours vous demandent souvent de composer
  la commande vous-même : c'est voulu.

## Scinder le terminal

Le bouton **s Scinder le terminal**, au-dessus du terminal, le coupe en deux.
Le nouveau terminal s'ouvre dessous, dans le même dossier. Pour un lab sur
machine virtuelle, il est connecté à la même machine.

```text
Avant                         Après
┌─ v Coller   s Scinder ──┐   ┌─ v Coller   s Scinder ──┐
│ Terminal local          │   │ Terminal local          │
│ $ _                     │   │   GNU nano  notes.txt   │
│                         │   │ ma première ligne       │
│                         │   ├─────────────────────────┤
│                         │   │ Terminal 2              │
│                         │   │ $ cat notes.txt         │
└─────────────────────────┘   └─────────────────────────┘
```

Un exemple :

1. Dans le terminal du haut, ouvrez un fichier : `nano notes.txt`.
2. Cliquez sur **Scinder le terminal**.
3. Dans le terminal du bas, regardez le fichier : `cat notes.txt`.
4. Revenez en haut, modifiez le fichier, enregistrez avec Ctrl+O, puis relancez
   `cat` en bas.

Passez d'un terminal à l'autre par un clic, ou avec F7 et F8. Pour fermer le
terminal du bas, tapez `exit` dedans.

## Valider et lire vos résultats

`4` lance la validation. Elle peut prendre quelques secondes, le temps que les
tests tournent sur la machine du lab.

La vue **Résultats** (`3`) montre votre note et chaque critère :

- **réussi** : ce point est bon ;
- **non réussi** : le message dit ce qui manque, sans donner la réponse ;
- **non évalué** : le test n'a pas pu tourner, ce n'est pas une erreur de votre
  part.

Dans une épreuve, seul le verdict s'affiche : réussi ou non réussi.

## Les indices

`h` ouvre une fenêtre qui annonce le coût du prochain indice et ce que vous
avez déjà dépensé. Rien n'est facturé à ce stade. Tapez `o` pour voir l'indice
et le payer, une autre touche pour annuler.

## Se déplacer

| Touche | Effet |
|---|---|
| `1` `2` `3`, Tab | Cours, Challenge, Résultats |
| ↑ ↓, molette | faire défiler le cours |
| Page Up, Page Down | une page à la fois |
| `/` | chercher un mot, Entrée pour le suivant |
| `n` `p` | section suivante ou précédente, quand le cours en a |
| F6 | passer du cours au terminal, et inversement |
| F7 F8 | panneau du dessus, du dessous |
| F5 | mettre le panneau en plein écran, ou le rétablir |
| F3 F4 | réduire ou agrandir le panneau |

Le panneau sous la souris prend la main : pointez simplement celui où vous
voulez taper.

## Plusieurs labs à la fois

Chaque lab ouvert depuis l'espace de formation a son onglet.

| Touche | Effet |
|---|---|
| Alt+q | revenir à l'espace de formation ; le lab reste ouvert |
| Alt+w | fermer l'onglet du lab |
| F10 | quitter DSOXLab. Si un programme tourne encore dans un terminal de lab (un éditeur, par exemple), DSOXLab le nomme et demande confirmation |

## Votre compte

Certains catalogues proposent un compte sur leur site. Dans l'espace de
formation, l'onglet **Compte** montre une pastille verte quand vous êtes
connecté, rouge sinon. `l` vous connecte, `p` envoie vos résultats, `o` vous
déconnecte. Le compte est facultatif : tous les labs se jouent sans lui.

## Quand ça coince

| Ce que vous voyez | Que faire |
|---|---|
| le collage n'arrive pas dans le terminal | pointez le terminal avec la souris, puis Ctrl+Maj+V |
| une commande ne rend pas la main | Ctrl+C dans le terminal |
| vous avez abîmé un fichier du lab | dans le terminal : `dsoxlab reset <lab>` |
| la validation dit « non évalué » | relancez-la ; si cela persiste, ouvrez l'onglet Journaux |
| l'écran est trop petit | F5 met le panneau en plein écran |
| vous ne savez plus où vous êtes | Alt+q revient à l'espace de formation |

Pour un diagnostic de votre installation : `d` dans l'espace de formation, ou
`dsoxlab doctor` dans un terminal.

## Aller plus loin

- `g` ouvre le guide du lab sur le site, avec ses schémas et ses captures.
- Toutes les commandes existent aussi en ligne de commande : `dsoxlab --help`.

## Fermer cette aide

Échap, `q`, ou le bouton **Fermer** en haut.
