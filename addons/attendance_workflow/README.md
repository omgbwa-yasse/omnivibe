# Add-on `attendance_workflow`

Parent : **attendance**. Statut : facultatif.

niveau de validation supplémentaire (direction) pour les longues absences, bloquant l'approbation.

- Écran : `/apps/attendance_workflow` (écran générique du kit sectoriel).
- API : `/api/v1/attendance_workflow/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `attendance_workflow.view`, `attendance_workflow.manage`, `attendance_workflow.operate`.
- Tests : `addons/attendance_workflow/tests`.
