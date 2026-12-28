# Add-on `accounting_ifrs_ledger`

Parent : **accounting**. Statut : facultatif.

retraitement IFRS : correspondance des comptes SYSCOHADA vers les postes IFRS, écritures de retraitement, états IFRS.

- Écran : `/apps/accounting_ifrs_ledger` (écran générique du kit sectoriel).
- API : `/api/v1/accounting_ifrs_ledger/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `accounting_ifrs_ledger.view`, `accounting_ifrs_ledger.manage`, `accounting_ifrs_ledger.operate`.
- Tests : `addons/accounting_ifrs_ledger/tests`.
