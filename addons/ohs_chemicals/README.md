# Add-on `ohs_chemicals`

Parent : **ohs**. Statut : facultatif.

produits chimiques : fiches de données de sécurité, pictogrammes, stockage par zone, exposition des salariés.

- Écran : `/apps/ohs_chemicals` (écran générique du kit sectoriel).
- API : `/api/v1/ohs_chemicals/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `ohs_chemicals.view`, `ohs_chemicals.manage`, `ohs_chemicals.operate`.
- Tests : `addons/ohs_chemicals/tests`.
