# Add-on `import_quickbooks`

Parent : **data_import**. Statut : facultatif.

Reprise des données QuickBooks (comptes, clients, fournisseurs, articles, écritures) par fichiers d'export.

- Écran : `/apps/import_quickbooks` (écran générique du kit sectoriel).
- API : `/api/v1/import_quickbooks/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `import_quickbooks.view`, `import_quickbooks.manage`, `import_quickbooks.operate`.
- Tests : `addons/import_quickbooks/tests`.
