# Add-on `bulk_scanning`

Parent : **archives**. Statut : facultatif.

Lots de numérisation : séparation des documents par page code-barres, OCR, classement dans l'archivage.

- Écran : `/apps/bulk_scanning` (écran générique du kit sectoriel).
- API : `/api/v1/bulk_scanning/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `bulk_scanning.view`, `bulk_scanning.manage`, `bulk_scanning.operate`.
- Tests : `addons/bulk_scanning/tests`.
