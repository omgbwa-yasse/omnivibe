# Add-on `ohs_medical`

Parent : **ohs**. Statut : facultatif.

visites médicales du travail (embauche, périodique, reprise) : échéances, aptitude, restrictions, alertes.

- Écran : `/apps/ohs_medical` (écran générique du kit sectoriel).
- API : `/api/v1/ohs_medical/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `ohs_medical.view`, `ohs_medical.manage`, `ohs_medical.operate`.
- Tests : `addons/ohs_medical/tests`.
