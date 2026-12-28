# Add-on `accounting_einvoice_archive`

Parent : **accounting**. Statut : facultatif.

archivage probant des factures émises : empreinte chaînée, conservation 10 ans, vérification d'intégrité.

- Écran : `/apps/accounting_einvoice_archive` (écran générique du kit sectoriel).
- API : `/api/v1/accounting_einvoice_archive/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `accounting_einvoice_archive.view`, `accounting_einvoice_archive.manage`, `accounting_einvoice_archive.operate`.
- Tests : `addons/accounting_einvoice_archive/tests`.
