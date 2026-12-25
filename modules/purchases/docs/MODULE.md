# 18 — Purchases (`purchases`)

Module 18 Achats: purchase orders to suppliers, partial receptions into stock.

**Dépend de** : contacts, tax_engine, products, stock  
**Version** : 0.1.0

## Objets

| Classe | Champs |
|---|---|
| `PurchaseOrder` | number, supplier, state, date, expected_date, currency, warehouse, origin, total |
| `PurchaseLine` | order, product, label, quantity, unit_price, received |
| `SupplierPrice` | supplier, product, price, lead_days, minimum_quantity |

## Règles de gestion

Module 18 Achats. Public interface: create_order(...), confirm(order), receive(order, quantities).

RG01 an order is confirmed with at least one line; RG02 a reception never exceeds what remains to receive;
RG03 stocked products are received into the order's warehouse at the order price (stock.move receipt);
RG04 a received or partially received order cannot be cancelled.

## Services (interface publique)

- `create_order()`
- `confirm_order()`
- `receive()` — `quantities` = {line_id: qty}; empty = receive everything that remains.
- `cancel_order()`

## Paramètres

- **P01** `numbering.order_pattern` (template, défaut `BC-{ENTITY}-{YYYY}-{SEQ:5}`)

## Droits

- `purchases.operate` : Exécuter les opérations métier du module (transitions, encaissements, clôtures)
- `purchases.view` : Consulter les données du module
- `purchases.manage` : Créer et modifier les fiches et référentiels du module

## Événements émis

- `purchase.confirmed`
- `purchase.received`

## API

CRUD sur `/api/v1/purchases/<objet>s` pour chaque classe (lecture `purchases.view`, écriture `purchases.manage` ; états, numéros et montants calculés non modifiables).

- `POST /api/v1/purchases/<PurchaseOrder>/<id>/confirm` (`purchases.operate`)
- `POST /api/v1/purchases/<PurchaseOrder>/<id>/receive` (`purchases.operate`)
- `POST /api/v1/purchases/<PurchaseOrder>/<id>/cancel` (`purchases.operate`)

## Tests

`modules/purchases/tests/test_services.py`
