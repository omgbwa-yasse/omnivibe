# API REST — module associations_volunteers

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/associations_volunteers/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Bénévoles | `associations_volunteers/volunteers` | active, entity_id, id, member, member_id | — | — |
| Missions bénévoles | `associations_volunteers/missions` | association_id, ends_on, entity_id, id, starts_on, status, title | — | — |
| Candidatures aux missions | `associations_volunteers/applications` | entity_id, id, member_id, mission, mission_id, status | accept, decline | — |

## Événements émis

