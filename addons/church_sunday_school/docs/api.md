# API REST — module church_sunday_school

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/church_sunday_school/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Classes | `church_sunday_school/classes` | code, entity_id, id, name | — | — |
| Moniteurs | `church_sunday_school/monitors` | entity_id, id, member_id, school_class_id, trained_on | — | — |
| Enfants | `church_sunday_school/children` | birth_date, entity_id, id, name, parent_id, school_class_id | — | — |
| Personnes autorisées | `church_sunday_school/pickups` | child_id, code, entity_id, id, name | — | — |
| Séances | `church_sunday_school/sessions` | date, entity_id, id, monitor_id, school_class_id, status | close | check_in, roll |
| Arrivées et départs | `church_sunday_school/presences` | checked_in_at, child_id, entity_id, id, picked_up_at, picked_up_by_id, session_id | — | check_out |

## Événements émis

