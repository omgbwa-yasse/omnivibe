# Écritures de paie (`accounting_payroll`)

À la clôture de la paie, l'écriture des salaires est passée au journal OD : rubriques de gains au débit, retenues au crédit de l'organisme, parts patronales, net à payer au 422 par salarié. L'écriture est bloquée si une rubrique n'a pas de compte ou si le total ne correspond pas aux bulletins.

- Modules requis : Paie (27), Comptabilité (18)
- Écran : `/accounting/payroll`
- Paramètres : voir `omni_manifest.yaml` (section Add-ons)
- Le pack Cameroun ajoute les comptes 421, 641, 664 et 668.

Activation : ajouter `accounting_payroll` à `OMNI_ENABLED_MODULES`, puis `manage.py migrate`.
