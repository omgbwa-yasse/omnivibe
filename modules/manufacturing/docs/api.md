# API REST — module manufacturing

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/manufacturing/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Postes de travail | `manufacturing/workcenters` | code, entity_id, id, name | — | oee |
| Motifs d'arrêt | `manufacturing/downtime-reasons` | code, entity_id, id, name | — | — |
| Motifs de rebut | `manufacturing/scrap-reasons` | code, entity_id, id, name | — | — |
| Points de contrôle (HACCP) | `manufacturing/control-points` | code, entity_id, id, name | — | — |
| Nomenclatures | `manufacturing/boms` | code, entity_id, id, product_id, status | activate, obsolete, revise | cost |
| Composants | `manufacturing/bom-lines` | bom_id, component_id, entity_id, id, sub_bom_id | — | — |
| Gamme opératoire | `manufacturing/routing` | bom_id, entity_id, id, name, workcenter_id | — | — |
| Ordres de fabrication | `manufacturing/orders` | bom_id, done_on, entity_id, id, lot_id, number, planned_end, planned_start, status | confirm, finish, cancel | variance, trace |
| Composants à consommer | `manufacturing/order-components` | component_id, entity_id, id, lot_id, order_id | — | — |
| Opérations | `manufacturing/work-orders` | entity_id, finished_at, id, name, order_id, started_at, status, workcenter_id | — | start, finish |
| Rebuts | `manufacturing/scraps` | date, entity_id, id, order_id, product_id, reason_id | — | — |
| Arrêts | `manufacturing/downtimes` | date, entity_id, id, reason_id, work_order_id, workcenter_id | — | — |
| Contrôles qualité | `manufacturing/quality-checks` | date, entity_id, id, order_id, point_id, result | — | — |

## Événements émis

- `manufacturing.bom.activated`
- `manufacturing.bom.obsoleted`
- `manufacturing.order.cancelled`
- `manufacturing.order.confirmed`
- `manufacturing.order.done`
