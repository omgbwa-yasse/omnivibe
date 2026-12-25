# API REST — module construction

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/construction/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Unités d'ouvrage | `construction/work-units` | code | — | — |
| Chantiers | `construction/sites` | client_id, code, project_id, status | start, suspend, resume, receive, close | issue_material, order_materials, margin |
| Devis métrés (DQE) | `construction/estimates` | number, site_id, status | send, accept, refuse | — |
| Lignes de devis | `construction/estimate-lines` | estimate_id, lot | — | — |
| Situations de travaux | `construction/statements` | period_end, site_id, status | validate, invoice | progress |
| Avancement par poste | `construction/statement-lines` | item_id, statement_id | — | — |
| Sous-traitance | `construction/subcontracts` | site_id, status, subcontractor_id | activate, complete, terminate | pay |
| Journal de chantier | `construction/diary` | date, site_id | — | — |
| Sorties de matériaux | `construction/material-issues` | date, product_id, site_id | — | — |

## Événements émis

- `construction.estimate.accepted`
- `construction.estimate.sent`
- `construction.site.closed`
- `construction.site.received`
- `construction.site.started`
- `construction.site.suspended`
- `construction.statement.invoiced`
- `construction.statement.validated`
- `construction.subcontract.activated`
