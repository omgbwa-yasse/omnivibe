# 19 — Inventory (`stock`)

Module 19 Stock: warehouses, lots with expiry, quantities on hand, traced moves (T4),
reorder rules and physical inventories.

**Dépend de** : products  
**Version** : 0.1.0

## Objets

| Classe | Champs |
|---|---|
| `Warehouse` | code, name, kind, is_default, is_active |
| `Lot` | product, code, expiry_date, produced_on |
| `Quant` | product, warehouse, lot, quantity, average_cost |
| `StockMove` | kind, product, quantity, source, destination, lot, unit_cost, date, reference, reason |
| `ReorderRule` | product, warehouse, minimum, maximum |
| `Inventory` | warehouse, date, state |
| `InventoryLine` | inventory, product, lot, theoretical, counted |

## Règles de gestion

Module 19 Stock services. Public interface for the other modules:

    move(entity=, product=, quantity=, kind=, source=None, destination=None, lot=None, unit_cost=None,
         reference="", reason="", actor=None) -> StockMove
    available(product, warehouse=None, lot=None) -> Decimal
    default_warehouse(entity) -> Warehouse
    get_lot(entity, product, code, expiry_date=None) -> Lot

RG01 quantity > 0; RG02 receipt/production/return need a destination, issue/loss/consumption a source,
transfer both (different); RG03 no negative stock unless P01; RG04 average cost updated on entries;
RG05 expired lots cannot be issued or sold; RG06 crossing the reorder minimum emits stock.below_minimum;
RG07 a validated inventory creates one adjustment per difference and is locked.

## Services (interface publique)

- `default_warehouse()`
- `get_lot()`
- `available()`
- `move()`
- `adjust()`
- `reorder_suggestions()`
- `start_inventory()`
- `validate_inventory()`
- `expiring_lots()`

## Paramètres

- **P01** `moves.allow_negative` (boolean, défaut `False`)
- **P02** `valuation.method` (choice, défaut `average`)

## Droits

- `stock.operate` : Exécuter les opérations métier du module (transitions, encaissements, clôtures)
- `stock.view` : Consulter les données du module
- `stock.manage` : Créer et modifier les fiches et référentiels du module

## Événements émis

- `stock.moved`
- `stock.below_minimum`
- `stock.inventory_validated`

## API

CRUD sur `/api/v1/stock/<objet>s` pour chaque classe (lecture `stock.view`, écriture `stock.manage` ; états, numéros et montants calculés non modifiables).

- `POST /api/v1/stock/<Inventory>/<id>/validate` (`stock.operate`)

## Tests

`modules/stock/tests/test_services.py`
