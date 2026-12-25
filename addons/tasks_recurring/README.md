# Tâches récurrentes (`tasks_recurring`)

Une règle (tous les N jours, semaines ou mois) crée la tâche à chaque échéance, assignée à la même personne. Par défaut, la tâche n'est pas recréée tant que la précédente est ouverte (P02). Commande quotidienne `tasks_recurring_run`.

- Modules requis : Tâches
- Écran : `/tasks/recurring`
- Paramètres : voir `omni_manifest.yaml` (section Add-ons)

Activation : ajouter `tasks_recurring` à `OMNI_ENABLED_MODULES`, puis `manage.py migrate`.
