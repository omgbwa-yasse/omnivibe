# 147 Bureau — Cahier de recette

Deux comptes d'une même entité, Léa et Paul, dans deux navigateurs.

| N° | Scénario | Résultat attendu | OK / KO |
|---|---|---|---|
| R01 | Léa crée une note depuis un modèle et écrit | « Enregistré » ; le texte est là après rechargement | |
| R02 | Léa partage en modification avec Paul ; tous deux écrivent | Chacun voit le texte et le curseur de l'autre | |
| R03 | Léa passe Paul en consultation | Paul ne peut plus écrire | |
| R04 | Paul suggère un autre texte ; Léa accepte | Le passage est remplacé, le fil est fermé | |
| R05 | Léa nomme une version, modifie, compare, restaure | Les différences s'affichent ; l'ancien texte revient chez les deux | |
| R06 | Importer un .docx, un .xlsx et un .pptx | Ils s'ouvrent ; l'original se télécharge à l'identique | |
| R07 | Importer un fichier abîmé | Il est gardé comme simple fichier | |
| R08 | Exporter les trois et les ouvrir dans Office | Textes, formules, tableaux et graphiques sont modifiables | |
| R09 | Créer un lien d'un jour, l'ouvrir sans compte, le révoquer | Lecture seule, puis lien refusé | |
| R10 | Dans la feuille, Léa insère une ligne pendant que Paul saisit | La valeur de Paul reste sur sa ligne | |
| R11 | Présenter en plein écran | Avance et recul au clavier, sortie avec Échap | |
| R12 | Demander une correction à l'assistant, puis refuser | Le document ne change pas | |
| R13 | Jeter un document partagé, puis le restaurer | Il disparaît chez Paul, puis revient | |
| R14 | Dépasser la place autorisée | Refus avec message | |
| R15 | Ouvrir un document d'un espace de travail, modifier, enregistrer dans l'espace | Nouvelle version dans l'espace | |
| R16 | Refaire R01 et R02 au téléphone | Écrans utilisables, sans défilement latéral de la page | |
| R17 | Créer une note avec une liste à cocher, l'épingler, poser un rappel dans 5 minutes | La note est en tête ; la notification arrive au plus 5 minutes après l'heure | |
| R18 | Partager une note, l'archiver chez Léa | Elle reste visible chez Paul | |
| R19 | Créer un tableau croisé à partir de trois colonnes | Une nouvelle feuille donne les totaux exacts | |
| R20 | Présenter avec la fenêtre de l'orateur | Les deux écrans avancent ensemble ; la fenêtre se ferme à la fin | |
| R21 | Choisir chacun des quatre affichages, puis recharger la page | Le dernier choix est gardé ; les vignettes montrent la première page | |
| R22 | Archiver un dossier de deux documents en PDF/A | Deux fiches dans la rubrique choisie, repère vert dans le Bureau | |
| R23 | Archiver de nouveau sans changement, puis après une modification | Refus, puis version 2 sur la même fiche | |
