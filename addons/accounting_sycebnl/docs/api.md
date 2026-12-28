# API REST — module accounting_sycebnl

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/accounting_sycebnl/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Rubriques de trésorerie | `accounting_sycebnl/cash-categories` | code, entity_id, id, kind, name | — | — |
| Subventions et fonds dédiés | `accounting_sycebnl/grants` | code, donor_id, end, entity_id, id, kind, name, report_due, start, status | activate, close | report |
| Versements et emplois | `accounting_sycebnl/grant-movements` | date, entity_id, grant_id, id, kind, label | — | — |
| Livre de trésorerie (SMT) | `accounting_sycebnl/cash-book` | category_id, date, entity_id, grant_id, id, label, means, number | — | — |

## Événements émis

- `accounting_sycebnl.grant.activated`
- `accounting_sycebnl.grant.closed`
