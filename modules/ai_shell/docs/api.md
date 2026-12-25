# API REST — module ai_shell

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/ai_shell/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Journal des commandes | `ai_shell/journal` | channel, entity_id, id, status, target, token_id, user_id, verb | — | — |
| Commandes à confirmer | `ai_shell/pending` | channel, entity_id, id, status, user_id | — | — |
| Jetons d'accès MCP | `ai_shell/tokens` | entity_id, id, name, scope, user_id | — | revoke |
| Politiques par module | `ai_shell/policies` | access, entity_id, id, module | — | — |

## Événements émis

