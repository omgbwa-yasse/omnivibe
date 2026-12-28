# API REST — module internal_audit_analytics

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/internal_audit_analytics/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Tests analytiques | `internal_audit_analytics/tests` | code, entity_id, id, kind, name | — | — |
| Analyses des écritures | `internal_audit_analytics/runs` | end, entity_id, id, ran_at, start | — | run |
| Anomalies | `internal_audit_analytics/anomalies` | account, date, description, entity_id, id, run_id, status, test_id | justify, escalate | — |

## Événements émis

- `internal_audit_analytics.anomaly.escalated`
- `internal_audit_analytics.anomaly.justified`
