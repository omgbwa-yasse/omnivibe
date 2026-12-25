# 12 Tâches — Étape 5 : diagramme d'états

Statut : validé (« finalise », 29/11/2026).

```mermaid
stateDiagram-v2
  [*] --> todo : A01/A02 create
  todo --> in_progress : A05 start
  todo --> done : A06 complete
  in_progress --> done : A06 complete
  todo --> cancelled : A07 cancel
  in_progress --> cancelled : A07 cancel
  done --> todo : A08 reopen
  cancelled --> todo : A08 reopen
```

| De | Vers | Action | Qui | Condition | Événement |
|----|------|--------|-----|-----------|-----------|
| — | todo | create | `add_task` / système | — | `task.created` |
| todo | in_progress | start | affecté, `change_task` | — | `task.started` |
| todo, in_progress | done | complete | affecté, `change_task` | aucune sous-tâche ouverte | `task.completed` |
| todo, in_progress | cancelled | cancel | auteur, `change_task` | motif | `task.cancelled` |
| done, cancelled | todo | reopen | auteur, affecté, `change_task` | parente ouverte | `task.reopened` |
| ouverte | même état | assign / update | `assign_task` / auteur, affecté, `change_task` | — | `task.assigned` / `task.updated` |

**Interdit (testé)** : start depuis in_progress, done ou cancelled ; complete ou cancel depuis done ou cancelled ; reopen depuis todo ou in_progress ; assign ou update sur une tâche fermée ; sous-tâche d'une sous-tâche ; terminer une parente avec une sous-tâche ouverte ; modifier `status` directement ; supprimer.
