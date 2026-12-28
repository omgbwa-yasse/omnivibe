# Add-on `ohs_lockout`

Parent : **ohs**. Statut : facultatif.

consignation des énergies : isolement, vérification par un tiers, cadenas individuels, déconsignation.

- Écran : `/apps/ohs_lockout` (écran générique du kit sectoriel).
- API : `/api/v1/ohs_lockout/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `ohs_lockout.view`, `ohs_lockout.manage`, `ohs_lockout.operate`.
- Tests : `addons/ohs_lockout/tests`.
