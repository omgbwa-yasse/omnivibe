# Échéances des tâches dans l'agenda (`tasks_calendar`)

Chaque tâche ouverte avec une échéance et une personne assignée apparaît, toute la journée, dans l'agenda personnel de cette personne (événement privé). Le changement de date ou d'assigné déplace l'événement ; une tâche terminée ou annulée le retire. `POST /api/v1/tasks_calendar/sync` rattrape les tâches existantes.

- Modules requis : Tâches, Calendrier
- Écran : agenda personnel
- Paramètres : voir `omni_manifest.yaml` (section Add-ons)

Activation : ajouter `tasks_calendar` à `OMNI_ENABLED_MODULES`, puis `manage.py migrate`.
