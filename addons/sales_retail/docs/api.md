# API REST — module sales_retail

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/sales_retail/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Conditionnements | `sales_retail/packagings` | barcode, entity_id, id, name, product_id | — | — |
| Crédit clients | `sales_retail/credits` | customer_id, entity_id, id | — | situation |
| Précommandes | `sales_retail/preorders` | customer_id, entity_id, expected_on, id, number, product_id, status | arrive, deliver, cancel | — |
| Retours fournisseurs | `sales_retail/supplier-returns` | entity_id, id, number, product_id, reason, status, supplier_id | send, credit, cancel | — |

## Événements émis

- `sales_retail.preorder.arrived`
- `sales_retail.preorder.delivered`
- `sales_retail.return.credited`
- `sales_retail.return.sent`
