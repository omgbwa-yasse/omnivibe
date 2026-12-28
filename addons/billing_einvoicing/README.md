# Add-on `billing_einvoicing`

Parent : **cloud_billing**. Statut : facultatif.

facturation électronique certifiée des factures d'abonnement, par la plateforme de tax_einvoicing.

- Écran : `/apps/billing_einvoicing` (écran générique du kit sectoriel).
- API : `/api/v1/billing_einvoicing/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `billing_einvoicing.view`, `billing_einvoicing.manage`, `billing_einvoicing.operate`.
- Tests : `addons/billing_einvoicing/tests`.
