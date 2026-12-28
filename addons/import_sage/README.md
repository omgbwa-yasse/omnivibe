# Add-on `import_sage`

Parent : **data_import**. Statut : facultatif.

Reprise des données Sage (plan comptable, tiers, écritures, articles) par fichiers d'export.

- Écran : `/apps/import_sage` (écran générique du kit sectoriel).
- API : `/api/v1/import_sage/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `import_sage.view`, `import_sage.manage`, `import_sage.operate`.
- Tests : `addons/import_sage/tests`.
