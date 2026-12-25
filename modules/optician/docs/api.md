# API REST — module optician

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/optician/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Ordonnances de vue | `optician/prescriptions` | customer_id, date, entity_id | — | — |
| Commandes d'équipement | `optician/orders` | customer_id, date, entity_id, insurer_id, invoice_id, laboratory_id, number, prescription_id, promised_on, status | order, receive, deliver, cancel | — |
| Lignes (monture, verres) | `optician/order-lines` | description, entity_id, kind, order_id, product_id | — | — |

## Événements émis

- `optician.order.delivered`
- `optician.order.ordered`
- `optician.order.received`
