# Add-on `tasks_kanban_dnd`

Parent : **tasks**. Statut : facultatif.

tableau Kanban des tâches par glisser-déposer : colonnes par statut, ordre des cartes, changements passés par les services des tâches.

- Écran : `/apps/tasks_kanban_dnd` (écran générique du kit sectoriel).
- API : `/api/v1/tasks_kanban_dnd/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `tasks_kanban_dnd.view`, `tasks_kanban_dnd.manage`, `tasks_kanban_dnd.operate`.
- Tests : `addons/tasks_kanban_dnd/tests`.
