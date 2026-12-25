# 12 Tâches — Étape 4 : diagrammes d'activités

Statut : validé (« finalise », 29/11/2026).

```mermaid
flowchart TD
  subgraph AU[Auteur : agent, responsable ou add-on]
    A01[A01 Créer une tâche<br/>personne et/ou unité, échéance] --> E1((⚡ task.created))
    A02[A02 Ajouter une sous-tâche] --> E1
  end
  subgraph RE[Responsable d'unité]
    A03[A03 Affecter / réaffecter] --> E3((⚡ task.assigned))
    A04[A04 Modifier titre, échéance, priorité] --> E4((⚡ task.updated))
  end
  subgraph AF[Personne affectée]
    E1 --> A05[A05 Prendre en charge] --> E5((⚡ task.started))
    E5 --> D1{Sous-tâches ouvertes ?}
    D1 -- Non --> A06[A06 Terminer] --> E6((⚡ task.completed))
    D1 -- Oui --> W[Terminer d'abord les sous-tâches]
    A07[A07 Annuler, motif obligatoire] --> E7((⚡ task.cancelled))
    A08[A08 Rouvrir] --> E8((⚡ task.reopened))
  end
  subgraph TOUS[Tous les postes habilités]
    A09[A09 Mes tâches, mon unité, toutes ; Kanban]
    A10[A10 Consulter la tâche, ses sous-tâches, son origine, son historique]
  end
```

Processus de l'add-on `correspondence_tasks` : `mail.assigned` → tâche « Traiter le courrier IN-… » pour l'unité (créée ou réaffectée) ; `mail.answered`, `mail.closed`, `mail.dismissed` → tâche terminée.

| Code | Activité | Acteur | Règles métier | Événement |
|------|----------|--------|---------------|-----------|
| A01 | Créer | `add_task` (ou add-on, au nom du système) | Titre obligatoire ; unité et personne de l'entité ; affecter à autrui demande `assign_task` | `task.created` |
| A02 | Sous-tâche | `add_task` | Un seul niveau ; même entité que la parente ; parente ouverte | `task.created` |
| A03 | Affecter | `assign_task` | Tâche ouverte ; personne avec un poste dans l'entité | `task.assigned` |
| A04 | Modifier | `change_task`, ou auteur, ou affecté | Tâche ouverte | `task.updated` |
| A05 | Prendre en charge | Affecté, ou `change_task` | Depuis `todo` ; sans personne, l'acteur devient l'affecté | `task.started` |
| A06 | Terminer | Affecté, ou `change_task` | Depuis `todo` ou `in_progress` ; aucune sous-tâche ouverte | `task.completed` |
| A07 | Annuler | Auteur, ou `change_task` | Depuis `todo` ou `in_progress` ; motif obligatoire | `task.cancelled` |
| A08 | Rouvrir | Auteur, affecté, ou `change_task` | Depuis `done` ou `cancelled` ; parente ouverte | `task.reopened` |
| A09 | Lister, Kanban | `view_task` (+ ses propres tâches toujours visibles) | Périmètre entité ou unité | — |
| A10 | Consulter | Idem | — | — |
