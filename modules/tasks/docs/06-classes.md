# 12 Tâches — Étape 6 : diagramme de classes

Statut : validé (« finalise », 29/11/2026).

```mermaid
classDiagram
  class OmniModel { <<noyau>> UUID id; Entity entity; created_at/by; updated_at/by }
  class Task {
    string title
    text description
    Status status
    Priority priority
    date due_on
    string source_type
    string source_id
    string source_label
    text cancel_reason
    datetime completed_at
    +overdue() bool
  }
  OmniModel <|-- Task
  Task "*" --> "0..1" User : assignee
  Task "*" --> "0..1" Unit : unit
  Task "*" --> "0..1" Task : parent (un niveau)
```

| Champ | Type | Obligatoire | Contraintes | Description |
|-------|------|-------------|-------------|-------------|
| id | UUID | oui | clé | — |
| entity | FK Entity | oui | cloisonnement | — |
| title | char(200) | oui | non vide | Intitulé |
| description | text | non | — | Détails |
| status | enum todo/in_progress/done/cancelled | oui | services seulement | État |
| priority | enum low/normal/high | oui | défaut normal | Priorité |
| due_on | date | non | — | Échéance |
| assignee | FK User | non | poste dans l'entité | Personne affectée |
| unit | FK Unit | non | même entité | Unité affectée |
| parent | FK Task | non | un niveau, même entité, PROTECT | Tâche parente |
| source_type / source_id / source_label | char | non | index (entity, source_type, source_id) | Objet d'origine d'un autre module, sans clé étrangère (ex. `correspondence.mail`, UUID, « IN-2026-00004 ») |
| cancel_reason | text | si cancelled | CheckConstraint | Motif d'annulation |
| completed_at | datetime | si done | — | Date de fin |

Aucun champ sensible. Index : (entity, status), (entity, assignee, status), (entity, unit, status), (entity, source_type, source_id).
