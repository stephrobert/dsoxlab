# Enregistrer les démos et les captures

**Public :** vous maintenez dsoxlab et vous devez refaire la démo animée du
README, ou des captures de l'espace de formation pour un article, après un
changement de l'interface.

**Langue :** [English](./recording-demos.md) · [Français](./recording-demos.fr.md)

Tout se filme avec [vhs](https://github.com/charmbracelet/vhs), qui pilote un
vrai terminal et enregistre un GIF, une vidéo ou des captures PNG. L'espace de
formation tourne dans Zellij : rien n'est simulé, ce qu'on voit est ce que
l'apprenant obtient.

## La démo du README

```bash
vhs docs/demo.tape        # depuis la racine du dépôt, écrit docs/demo.gif
```

`docs/demo.tape` a besoin de `uv`, de Zellij et du réseau. Dans un dossier
jetable sous `~/.cache`, il installe la version publiée de dsoxlab et le
catalogue `applications-ia`. Votre propre état dsoxlab n'est jamais touché.
Changez la version dans la tape (`uv tool install dsoxlab==…`) après chaque
publication.

## Cliquer : vhs ne sait pas, on envoie la séquence souris

Certaines actions n'existent que sous forme de bouton, comme « Scinder le
terminal ». vhs n'a pas de commande de clic. Un terminal signale un clic au
programme par une séquence souris SGR, et vhs peut taper cette séquence :

```text
Type@0ms `<ESC>[<0;COLONNE;LIGNEM`
Sleep 200ms
Type@0ms `<ESC>[<0;COLONNE;LIGNEm`
```

- `<ESC>` est le vrai octet d'échappement (0x1B), écrit dans le fichier de la
  tape. Écrivez la tape avec un petit script pour que l'octet ne se perde pas.
- `M` est l'appui, `m` le relâchement. `COLONNE` et `LIGNE` comptent à partir de
  1, en cellules du terminal.
- `@0ms` est indispensable. À la vitesse de frappe normale, Zellij reçoit
  l'octet d'échappement seul, le prend pour la touche Échap, et le reste arrive
  dans le terminal sous forme de texte.

## Trouver où cliquer

Les positions dépendent de la taille (`Width`, `Height`, `FontSize`,
`Padding`). Mesurez-les une fois pour une taille donnée :

1. Copiez la tape, arrêtez-la après l'écran voulu, et ajoutez
   `Output mesure.txt`. vhs écrit alors aussi l'écran en texte, une image après
   l'autre.
2. Dans la dernière image, cherchez le libellé (par exemple
   `Split the terminal`). Son numéro de ligne donne la ligne. Sa largeur
   d'affichage jusqu'au libellé, plus un, donne la colonne. Un caractère large
   compte pour deux cellules.
3. Reportez ces nombres dans le clic.

## Les captures

`Screenshot "nom.png"` enregistre l'écran du moment. Mettez le nom entre
guillemets : vhs refuse un nom qui commence par un chiffre ou qui contient un
tiret.

Pour un article : 1920x1080, `FontSize 22`, `Padding 48`, interface en anglais
(`DSOXLAB_LANG=en`). Avant chaque prise, nettoyez le lab
(`dsoxlab clean <lab> --yes`). Sinon, l'espace de formation propose de reprendre
le lab au lieu de le lancer, et la suite de la tape part sur le mauvais écran.

## Vérifier le résultat

Une tape qui va jusqu'au bout ne prouve rien sur ce qu'elle a filmé. Extrayez
des images et regardez-les :

```bash
ffmpeg -i docs/demo.gif -vf fps=1/3 image%02d.png
montage image*.png -tile 4x6 -geometry 480x281+2+2 planche.png
```

Vérifiez que chaque étape apparaît : aide, labs, onglet du lab, terminal
scindé, challenge, validation, nettoyage. Les réponses d'un lab de démonstration
peuvent se lire : la démo est là pour faire comprendre comment marche un lab.

## Pièges déjà rencontrés

| Symptôme | Cause | Que faire |
| --- | --- | --- |
| Le clic écrit `0;95;6M…` dans le terminal | la séquence a été tapée lettre par lettre | `Type@0ms` |
| Le lab ne s'ouvre pas, `start … exit 2` | `start` exige git, absent d'une image minimale | installer git là où l'on filme |
| « Reprendre le lab » au lieu de « Lancer le lab » | le lab était resté actif d'une prise précédente | `dsoxlab clean <lab> --yes` avant de filmer |
| `parser: … Invalid command` sur `Screenshot` ou `Output` | nom de fichier ou chemin absolu sans guillemets | le mettre entre guillemets |
| Une session Zellij reste ouverte après un échec | vhs s'est arrêté avant F10 | la fermer avec `zellij kill-session <nom>` |
