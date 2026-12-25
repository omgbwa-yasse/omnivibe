# API REST — module warehousing

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/warehousing/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Réceptions (avis d'arrivée) | `warehousing/receipts` | customer_id, dock_id, entity_id, expected_on, number, status | arrive, receive, cancel | — |
| Lignes de réception | `warehousing/receipt-lines` | entity_id, item_id, location_id, receipt_id | — | — |
| Écarts de réception | `warehousing/discrepancies` | entity_id, kind, line_id, reason_id, receipt_id, status | notify, close | — |
| Rangements | `warehousing/putaways` | entity_id, location_id, receipt_id, status, suggested_id, unit_id | done | — |
| Stock par emplacement | `warehousing/stock` | customer_id, entity_id, hold, item_id, location_id, lot | — | relocate, hold, release |
| Mouvements | `warehousing/movements` | customer_id, date, entity_id, from_location_id, item_id, kind, to_location_id | — | — |
| Inventaires tournants | `warehousing/counts` | entity_id, number, status, zone_id | start, validate, cancel | — |
| Lignes d'inventaire | `warehousing/count-lines` | count_id, entity_id, item_id, location_id, reason_id, unit_id | — | — |
| Articles clients | `warehousing/items` | barcode, customer_id, description, entity_id, sku | — | — |
| Vagues de préparation | `warehousing/waves` | entity_id, number, planned_on, status | release, close | pick_list |
| Commandes de préparation | `warehousing/orders` | customer_id, entity_id, number, requested_on, status, wave_id | allocate, pick, ship, cancel | — |
| Lignes de commande | `warehousing/order-lines` | entity_id, item_id, order_id | — | — |
| Prélèvements | `warehousing/picks` | entity_id, line_id, location_id, order_id, status, unit_id | — | confirm |
| Colis expédiés (SSCC) | `warehousing/parcels` | entity_id, order_id, sscc | — | — |
| Contrats de stockage | `warehousing/agreements` | customer_id, entity_id, status | activate, end | bill |
| Grilles tarifaires | `warehousing/tariffs` | agreement_id, entity_id, kind, label | — | — |
| Prestations annexes | `warehousing/services` | agreement_id, date, entity_id, order_id, receipt_id, tariff_id | — | — |
| Relevés de facturation | `warehousing/statements` | agreement_id, entity_id, invoice_id | — | — |
| Emplacements | `warehousing/locations` | blocked, code, entity_id, kind, type_id, warehouse_id, zone_id | — | — |
| Zones | `warehousing/zones` | code, entity_id, kind, name, warehouse_id | — | — |
| Types d'emplacement | `warehousing/location-types` | code, entity_id, name | — | — |
| Motifs d'écart | `warehousing/reasons` | code, entity_id, name | — | — |

## Événements émis

- `warehousing.count.validated`
- `warehousing.discrepancy.notified`
- `warehousing.order.picked`
- `warehousing.order.shipped`
- `warehousing.receipt.arrived`
- `warehousing.receipt.received`
- `warehousing.stock.expiring`
- `warehousing.wave.released`
