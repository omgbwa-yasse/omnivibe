# Add-on `budgets_projects`

Parent : **budgets**. Statut : facultatif.

budget par projet : enveloppes par nature, consommé analytique, taux et alertes de dépassement.

- Écran : `/apps/budgets_projects` (écran générique du kit sectoriel).
- API : `/api/v1/budgets_projects/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `budgets_projects.view`, `budgets_projects.manage`, `budgets_projects.operate`.
- Tests : `addons/budgets_projects/tests`.
