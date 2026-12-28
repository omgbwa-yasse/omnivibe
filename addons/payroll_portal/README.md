# Add-on `payroll_portal`

Parent : **payroll**. Statut : facultatif.

le salarié consulte et télécharge ses bulletins clos et ses cumuls annuels ; accusés de lecture.

- Écran : `/moi/bulletins` (menu du compte).
- API : voir `urls.py` (me/payslips, me/payslips/<id>/pdf, me/summary, reads).
- Droits : `payroll_portal.view`, `payroll_portal.manage`, `payroll_portal.operate`.
- Tests : `addons/payroll_portal/tests`.
