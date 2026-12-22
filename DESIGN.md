# Luna — Design

## Direction retenue
**A · Style actuel, amélioré** (choisie le 22/12/2026, version 10.0) : bleu nuit et or, la réponse en haut, puis ce qu'il faut regarder dans l'ordre des heures. L'écran d'accueil « cockpit » (cyan, Orbitron) est conservé.

## Écrans
- **En-tête** : LUNA (accueil), lieu, Rouge, réglages. Si le texte agrandi ne tient plus, Rouge ne garde que son œil (`fitHeader`).
- **Ce soir** : verdict, étoiles, créneau, nuages, Lune, nuit noire ; puis « À voir, dans l'ordre » (heure de début à gauche). Toucher une ligne ouvre la carte à l'heure où l'astre est visible.
- **Ciel** : la carte occupe tout l'écran. En haut : heure (toucher = maintenant), Recentrer (seulement si zoomé), Masquer, Rouge. En bas, sous le pouce : fiche, heure, Boussole, Zodiaque, Constellations, Rechercher.
- Par défaut, la carte ne nomme que les planètes, la Lune et les étoiles les plus brillantes. Tout nom reste entier dans le cercle et ne recouvre rien (`nommer`).

## Palette (variables dans `index.html`)
- Fond `#070b1c`, carte `#101732`, bordure `#2a3560`, texte `#f3eedf`, texte 2 `#c9cbdb`, texte 3 `#aeb2c9`, or `#e6ca82` (texte sur or `#17142b`)
- Constellations `#a8dcff`, zodiaque `#f0c75e`
- **Rouge** : fond noir, textes blancs ou gris clair, passés dans un filtre `--rouge` (réglable de 90 à 255). Allumé = plein, éteint = contour.

## Polices (licence OFL, embarquées dans `index.html`)
- Cormorant Garamond 500/600 : titres. Fira Sans 400/500/600 : interface. Orbitron et Inter : accueil seulement.

## Signature
- La Lune inclinée comme on la voit d'ici, son bord éclairé vers le Soleil.
- Les heures en or, à gauche.

## À ne pas faire
- Zone tactile sous 48 px, police sous 12 px, texte vert ou bleu en mode rouge, message après un simple appui, étiquettes de constellations non demandées.
