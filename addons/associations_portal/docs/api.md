# API REST — module associations_portal

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/associations_portal/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Comptes adhérents | `associations_portal/accounts` | entity_id, id, last_login, member, member_id, status, user_id | — | — |
| Profils | `associations_portal/profiles` | code, entity_id, id, name | — | — |
| Droits d'accès | `associations_portal/rights` | entity_id, id, member, member_id, profile_id, valid_until | — | — |
| Réponses aux réunions | `associations_portal/replies` | entity_id, id, intention, meeting_id, member, member_id | — | — |
| Inscriptions aux activités | `associations_portal/registrations` | activity_id, entity_id, id, member, member_id, status | — | — |
| Promesses de cotisation | `associations_portal/pledges` | due_date, entity_id, id, label, member, member_id, status | accept, decline | — |

## Événements émis

