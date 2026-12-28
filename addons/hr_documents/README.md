# Add-on `hr_documents`

Parent : **hr**. Statut : facultatif.

attestations et certificats RH numérotés (travail, emploi, salaire), générés depuis le dossier.

- Écran : `/apps/hr_documents` (écran générique du kit sectoriel).
- API : `/api/v1/hr_documents/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `hr_documents.view`, `hr_documents.manage`, `hr_documents.operate`.
- Tests : `addons/hr_documents/tests`.
