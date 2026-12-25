# Add-on — Diagramme de Gantt (`projects_gantt`)

Parent : **Projets** (requiert Tâches). Statut : facultatif.

- **Ce qu'il fait** : chaque tâche du projet reçoit un début et une fin ; les liens « fin → début » (avec décalage) repoussent les tâches suivantes quand une tâche glisse ; le chemin critique apparaît en rouge, ainsi que la ligne du jour et les jalons. Les tâches du module 12 ne sont jamais modifiées.
- **Réglages** : P01 `auto_shift` (oui), P02 `working_days` (non).
- **API** : `GET projects_gantt/projects/<id>`, `POST links/<id>/schedule`, `POST dependencies`, `POST dependencies/<id>/delete`.
- **Écrans** : bouton « Gantt » sur la fiche projet → `/projects/<id>/gantt`.
- **Tests** : `addons/projects_gantt/tests`.
