# Add-on `billing_partners`

Parent : **cloud_billing**. Statut : facultatif.

revendeurs et apporteurs : comptes rattachés, commissions sur factures payées, relevés de commissions.

- Écran : `/apps/billing_partners` (écran générique du kit sectoriel).
- API : `/api/v1/billing_partners/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `billing_partners.view`, `billing_partners.manage`, `billing_partners.operate`.
- Tests : `addons/billing_partners/tests`.
