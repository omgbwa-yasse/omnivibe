# API REST — module historical_archives_portal

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/historical_archives_portal/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Comptes lecteurs en ligne | `historical_archives_portal/accounts` | category_id, email, entity_id, full_name, reader_id, status | validate, activate, reject, close | — |
| Demandes en ligne | `historical_archives_portal/requests` | account_id, entity_id, kind, reading_request_id, reproduction_id, reproduction_type_id, status, unit_id, wanted_on | accept, refuse | — |
| Pages | `historical_archives_portal/pages` | entity_id, published, title | — | — |
| Actualités | `historical_archives_portal/news` | entity_id, published, title | — | — |
| Fonds mis en avant | `historical_archives_portal/featured` | entity_id, unit_id | — | — |
| Journal des recherches | `historical_archives_portal/search-log` | entity_id, results | — | — |

## Événements émis

- `historical_archives_portal.account.activated`
- `historical_archives_portal.account.registered`
- `historical_archives_portal.account.rejected`
- `historical_archives_portal.account.validated`
- `historical_archives_portal.request.accepted`
- `historical_archives_portal.request.refused`
- `historical_archives_portal.request.submitted`
