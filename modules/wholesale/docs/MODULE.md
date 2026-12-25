# 90 — Wholesale and distribution (`wholesale`)

Module 90 Grossiste / distribution: customer price lists, sales reps, delivery rounds (tours) with a
van stock, sales on tour, customer returns.

**Dépend de** : sales, purchases, stock  
**Version** : 0.1.0

## Objets

| Classe | Champs |
|---|---|
| `PriceList` | name, default_discount |
| `PriceListItem` | price_list, product, price, min_quantity |
| `SalesRep` | contact, commission_percent, van |
| `Route` | name, weekday |
| `Tour` | route, rep, date, state, loaded, sold_amount, collected |
| `CustomerReturn` | customer, invoice, product, quantity, reason, resellable, state, credit_note |

## Règles de gestion

Module 90 Grossiste / distribution.

RG01 price for a customer: its price list item for the quantity reached, else product price minus the list's
default discount; RG02 loading a tour transfers stock to the rep's van; RG03 sales on tour leave the van and
are invoiced to the customer; RG04 closing a tour unloads what remains back to the main warehouse and
computes the rep commission; RG05 a return never exceeds the invoiced quantity; when accepted, a credit note
is issued and resellable goods go back to stock (else they are recorded as a loss).

## Services (interface publique)

- `price_for()`
- `load_tour()`
- `sell_on_tour()`
- `close_tour()`
- `process_return()`

## Paramètres

Aucun.

## Droits

- `wholesale.operate` : Exécuter les opérations métier du module (transitions, encaissements, clôtures)
- `wholesale.view` : Consulter les données du module
- `wholesale.manage` : Créer et modifier les fiches et référentiels du module

## Événements émis

- `wholesale.tour_started`
- `wholesale.tour_closed`
- `wholesale.return_processed`

## API

CRUD sur `/api/v1/wholesale/<objet>s` pour chaque classe (lecture `wholesale.view`, écriture `wholesale.manage` ; états, numéros et montants calculés non modifiables).

- `POST /api/v1/wholesale/<Tour>/<id>/close` (`wholesale.operate`)
- `POST /api/v1/wholesale/<CustomerReturn>/<id>/process` (`wholesale.operate`)

## Tests

`modules/wholesale/tests/test_services.py`
