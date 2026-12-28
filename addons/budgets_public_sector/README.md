# Add-on `budgets_public_sector`

Parent : **budgets**. Statut : facultatif.

chaîne de la dépense publique : visa du contrôle financier, engagement, liquidation, ordonnancement, paiement par le comptable public.

- Écran : `/apps/budgets_public_sector` (écran générique du kit sectoriel).
- API : `/api/v1/budgets_public_sector/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `budgets_public_sector.view`, `budgets_public_sector.manage`, `budgets_public_sector.operate`.
- Tests : `addons/budgets_public_sector/tests`.
