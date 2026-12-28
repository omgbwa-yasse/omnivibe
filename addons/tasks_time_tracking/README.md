# Add-on `tasks_time_tracking`

Parent : **tasks**. Statut : facultatif.

chronomètre et saisie du temps passé sur les tâches : un seul chronomètre actif par personne, totaux par tâche et par personne.

- Écran : `/apps/tasks_time_tracking` (écran générique du kit sectoriel).
- API : `/api/v1/tasks_time_tracking/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `tasks_time_tracking.view`, `tasks_time_tracking.manage`, `tasks_time_tracking.operate`.
- Tests : `addons/tasks_time_tracking/tests`.
