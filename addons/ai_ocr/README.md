# Add-on `ai_ocr`

Parent : **ai_gateway**. Statut : facultatif.

Lecture du texte des images et des scans de tous les modules (Tesseract), pour la recherche et l'IA.

- Écran : `/apps/ai_ocr` (écran générique du kit sectoriel).
- API : `/api/v1/ai_ocr/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `ai_ocr.view`, `ai_ocr.manage`, `ai_ocr.operate`.
- Tests : `addons/ai_ocr/tests`.
