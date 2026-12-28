# API REST — module accounting_analysis

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/accounting_analysis/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Balances importées | `accounting_analysis/imports` | entity_id, id, name, period_end | — | load, analysis |
| Lignes de balance | `accounting_analysis/import-lines` | account, balance_id, entity_id, id, label | — | — |

## Événements émis

