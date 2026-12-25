# 20 — Point of sale (`pos`)

Module 20 Point de vente: registers, cash sessions, tickets, payments by method.

**Dépend de** : sales, stock  
**Version** : 0.1.0

## Objets

| Classe | Champs |
|---|---|
| `PosRegister` | name, warehouse, is_active |
| `PosSession` | register, state, opened_at, closed_at, opening_cash, expected_cash, counted_cash, difference |
| `PosOrder` | session, number, customer, total, change, invoice, origin, state |
| `PosOrderLine` | order, product, label, quantity, unit_price, discount_percent |
| `PosPayment` | order, method, amount |

## Règles de gestion

Module 20 Point de vente. Public interface used by shop, restaurant, bakery, cinema, park…:

    open_session(register, opening_cash=0, actor=None) -> PosSession
    checkout(session, lines=[{product?, label?, quantity, unit_price?, discount_percent?, stock?}],
             payments=[{method, amount}], customer=None, origin="", actor=None) -> PosOrder
    close_session(session, counted_cash=, actor=None) -> PosSession

RG01 a ticket needs an open session; RG02 payments cover the total, only cash gives change;
RG03 stocked products leave the register's warehouse (stock.move issue), unless the line says stock=False
(the caller already moved it, e.g. restaurant ingredients); RG04 each ticket becomes a paid sales invoice;
RG05 a session closes once, the difference counted − expected is recorded and must stay within P02 unless
a reason is given; RG06 "credit" payments need a customer and leave the invoice open for that amount.

## Services (interface publique)

- `open_session()`
- `checkout()`
- `cash_expected()`
- `close_session()`
- `session_report()`

## Paramètres

- **P01** `numbering.ticket_pattern` (template, défaut `T-{ENTITY}-{YYYY}{MM}-{SEQ:6}`)
- **P02** `cash.max_difference` (decimal, défaut `0`)

## Droits

- `pos.operate` : Exécuter les opérations métier du module (transitions, encaissements, clôtures)
- `pos.view` : Consulter les données du module
- `pos.manage` : Créer et modifier les fiches et référentiels du module

## Événements émis

- `pos.session_opened`
- `pos.session_closed`
- `pos.order_paid`

## API

CRUD sur `/api/v1/pos/<objet>s` pour chaque classe (lecture `pos.view`, écriture `pos.manage` ; états, numéros et montants calculés non modifiables).

- `POST /api/v1/pos/<PosRegister>/<id>/open` (`pos.operate`)
- `POST /api/v1/pos/<PosSession>/<id>/close` (`pos.operate`)
- `POST /api/v1/pos/<PosSession>/<id>/report` (`pos.operate`)

## Tests

`modules/pos/tests/test_services.py`
