# API REST — module church_volunteers

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/church_volunteers/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Postes de service | `church_volunteers/positions` | code, entity_id, group_id, id, name | — | — |
| Bénévoles par poste | `church_volunteers/qualifications` | entity_id, id, member_id, position_id, since | — | — |
| Indisponibilités | `church_volunteers/unavailability` | end, entity_id, id, member_id, start | — | — |
| Planning des services | `church_volunteers/rota` | entity_id, id, member_id, position_id, service_id, status | confirm, decline, served, absent | — |
| Échanges de service | `church_volunteers/swaps` | assignment_id, entity_id, id, replacement_id, status | accept, refuse | — |

## Événements émis

