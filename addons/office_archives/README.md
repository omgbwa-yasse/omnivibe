# Archivage des documents du Bureau (`office_archives`)

Dans le Bureau, « Archiver… » classe un document, ou tous ceux d'un dossier, dans une rubrique de l'Archivage. Le fichier archivé est un PDF/A, un TIFF ou le fichier d'origine.

## Règles
- **RG01** Il faut pouvoir modifier le document et avoir le droit de classer dans l'Archivage. L'Archivage doit être configuré.
- **RG02** Le fichier est fait à partir du contenu enregistré. Le fichier modifiable peut être gardé comme version précédente.
- **RG03** Un document a une seule fiche dans l'Archivage. Archivé de nouveau après une modification, il y reçoit une nouvelle version ; sans modification, l'archivage est refusé. Si la fiche est close ou détruite, une nouvelle fiche est ouverte.

## Réglages (Bureau, section Add-ons)
| Code | Réglage | Valeur de départ |
|---|---|---|
| P20 | Format proposé | PDF/A |
| P21 | Garder aussi le fichier modifiable | non |
| P22 | Finesse des fichiers TIFF | 300 points par pouce |
| P23 | TIFF en couleur | oui |

## Limites
- Un son, une vidéo, ou un fichier Word, Excel ou PowerPoint non ouvert dans son éditeur ne se convertit pas : choisir « Format d'origine » si l'Archivage accepte ce type.
- Les signes absents des polices livrées (emojis, chinois, arabe…) sont signalés après l'archivage.
- 200 documents au plus par envoi.

Requiert Bureau (147) et Archivage (14) configuré. Table propre : la fiche d'archivage de chaque document.

Tests : `python -m pytest addons/office_archives --nomigrations -q`
