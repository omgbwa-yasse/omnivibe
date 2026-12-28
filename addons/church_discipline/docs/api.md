# API REST — module church_discipline

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/church_discipline/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Mesures | `church_discipline/measures` | code, entity_id, id, name | — | — |
| Comité de discipline | `church_discipline/committee` | entity_id, id, member_id, since | — | — |
| Dossiers | `church_discipline/cases` | decided_on, entity_id, id, measure_end, measure_id, member_id, number, reported_on, status | hear, decide, appeal, restore, close | — |
| Récusations | `church_discipline/recusals` | case_id, committee_member_id, entity_id, id | — | — |
| Auditions | `church_discipline/hearings` | case_id, date, entity_id, id | — | — |
| Plan de restauration | `church_discipline/restoration` | case_id, done_on, due_on, entity_id, id | — | — |

## Événements émis

- `church_discipline.case.decided`
