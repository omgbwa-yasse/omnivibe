# Add-on `tax_einvoicing`

Parent : **tax_engine**. Statut : facultatif.

facturation électronique certifiée : envoi des factures à l'administration fiscale, identifiant et QR code, rejets.

- Écran : `/apps/tax_einvoicing` (écran générique du kit sectoriel).
- API : `/api/v1/tax_einvoicing/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `tax_einvoicing.view`, `tax_einvoicing.manage`, `tax_einvoicing.operate`.
- Tests : `addons/tax_einvoicing/tests`.
