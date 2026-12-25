# Temps passés facturés (`projects_timesheet_billing`)

Les membres saisissent leurs heures (12 h par jour au plus, pas de date future). Le chef de projet choisit le client et les taux horaires, puis facture les heures non facturées : une ligne par personne et par taux.

- Modules requis : Projets, Ventes
- Écran : `/projects/<id>/time`
- Paramètres : voir `omni_manifest.yaml` (section Add-ons)

Activation : ajouter `projects_timesheet_billing` à `OMNI_ENABLED_MODULES`, puis `manage.py migrate`.
