# 45 — Restaurant (`restaurant`)

Module 45 Restaurant: floors and tables, menus, recipes (food cost), orders by table, kitchen screen.

**Dépend de** : stock, pos  
**Version** : 0.1.0

## Objets

| Classe | Champs |
|---|---|
| `Floor` | name |
| `Table` | floor, name, seats, state |
| `KitchenStation` | name |
| `MenuItem` | product, course, station, is_available |
| `RecipeLine` | item, ingredient, quantity |
| `RestaurantOrder` | table, covers, waiter, takeaway, state, opened_at, pos_order |
| `OrderLine` | order, item, quantity, unit_price, notes, kitchen_state, sent_at |

## Règles de gestion

Module 45 Restaurant.

RG01 an order opens on a free table (which becomes occupied) or as takeaway; RG02 unavailable items cannot
be ordered; RG03 sending to the kitchen consumes the recipe ingredients from stock (19) and locks the line;
RG04 a sent line can only be cancelled with a reason (ingredients are recorded as loss);
RG05 kitchen states: new → sent → ready → served; RG06 food cost = Σ ingredient average cost × quantity,
margin = price − cost; RG07 payment goes through 20 Point de vente without moving the dish stock
(ingredients already consumed); the table is freed.

## Services (interface publique)

- `open_order()`
- `add_items()`
- `send_to_kitchen()`
- `mark_line()`
- `cancel_line()`
- `kitchen_queue()`
- `food_cost()`
- `pay()`

## Paramètres

Aucun.

## Droits

- `restaurant.operate` : Exécuter les opérations métier du module (transitions, encaissements, clôtures)
- `restaurant.view` : Consulter les données du module
- `restaurant.manage` : Créer et modifier les fiches et référentiels du module

## Événements émis

- `restaurant.order_sent`
- `restaurant.order_ready`
- `restaurant.order_paid`

## API

CRUD sur `/api/v1/restaurant/<objet>s` pour chaque classe (lecture `restaurant.view`, écriture `restaurant.manage` ; états, numéros et montants calculés non modifiables).

- `POST /api/v1/restaurant/<RestaurantOrder>/<id>/send` (`restaurant.operate`)
- `POST /api/v1/restaurant/<OrderLine>/<id>/ready` (`restaurant.operate`)
- `POST /api/v1/restaurant/<OrderLine>/<id>/served` (`restaurant.operate`)
- `POST /api/v1/restaurant/<OrderLine>/<id>/cancel` (`restaurant.operate`)
- `POST /api/v1/restaurant/<MenuItem>/<id>/food-cost` (`restaurant.operate`)

## Tests

`modules/restaurant/tests/test_services.py`
