# PowerPoint (`office_slides`)

Présentations du Bureau : dispositions, cinq thèmes, textes, formes, images, tableaux, graphiques, notes de l'orateur et mode présentation. Il ouvre et enregistre les fichiers .pptx ; textes, tableaux et graphiques y restent modifiables.

Animations, vidéos et diagrammes SmartArt ne sont pas repris ; ils restent dans le fichier d'origine.

Add-on du module 147 Bureau, sans table propre. `pptx_read.py` et `pptx_write.py` utilisent python-pptx ; `deck.py` décrit le contenu. Les thèmes sont les mêmes que dans `frontend/src/components/office/slides/model.ts` (un test le vérifie).
