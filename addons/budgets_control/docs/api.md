# API REST — module budgets_control

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/budgets_control/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Seuils d'alerte | `budgets_control/levels` | code, entity_id, id, name | — | — |
| Écarts budgétaires | `budgets_control/alerts` | entity_id, id, level_id, month, status | explain | — |

## Événements émis

- `budgets_control.alert.explained`
