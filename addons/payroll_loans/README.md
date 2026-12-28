# Add-on `payroll_loans`

Parent : **payroll**. Statut : facultatif.

prêts et avances sur salaire : échéancier, quotité cessible, retenue automatique en paie.

- Écran : `/apps/payroll_loans` (écran générique du kit sectoriel).
- API : `/api/v1/payroll_loans/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `payroll_loans.view`, `payroll_loans.manage`, `payroll_loans.operate`.
- Tests : `addons/payroll_loans/tests`.
