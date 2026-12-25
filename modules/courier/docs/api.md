# API REST — module courier

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/courier/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Courses | `courier/orders` | courier_id, customer_id, description, dropoff_zone_id, entity_id, late, merchant_id, number, pickup_zone_id, route_id, service_level_id, status | assign, pickup, deliver, fail, cancel | live |
| Arrêts | `courier/stops` | entity_id, order_id, state | — | complete |
| Tournées | `courier/routes` | courier_id, date, entity_id, number, status, zone_id | start, close | plan |
| Historique des courses | `courier/events` | code, entity_id, order_id | — | — |
| Incidents | `courier/incidents` | entity_id, order_id, status, type_id | resolve | — |
| Notes des clients | `courier/ratings` | entity_id, order_id, score | — | — |
| Livreurs | `courier/couriers` | entity_id, home_zone_id, name, plate, status, user_id, vehicle | start_shift, end_shift | ping, remit |
| Documents des livreurs | `courier/documents` | courier_id, entity_id, expires_on, kind, number | — | — |
| Positions | `courier/track` | courier_id, entity_id, order_id | — | — |
| Remises d'espèces | `courier/remittances` | courier_id, date, entity_id, status | validate | — |
| Rémunération des livreurs | `courier/courier-payouts` | courier_id, entity_id, status | pay | — |
| Reversements aux marchands | `courier/merchant-payouts` | entity_id, merchant_id, status | pay | — |
| Marchands | `courier/merchants` | billing, contact_id, entity_id, is_active | — | — |
| Zones | `courier/zones` | code, entity_id, name | — | — |
| Tarifs de zone à zone | `courier/zone-fares` | entity_id, from_zone_id, to_zone_id | — | — |
| Niveaux de service | `courier/service-levels` | code, entity_id, name | — | — |
| Types d'incident | `courier/incident-types` | code, entity_id, name | — | — |

## Événements émis

- `courier.cash.over_limit`
- `courier.cash.remitted`
- `courier.courier.paid`
- `courier.merchant.paid`
- `courier.order.assigned`
- `courier.order.delivered`
- `courier.order.failed`
- `courier.order.picked_up`
- `courier.route.started`
