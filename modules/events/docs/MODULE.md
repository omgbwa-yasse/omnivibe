# 59 — Events (`events`)

Module 59 Événementiel: events, ticket types with quotas, tickets with unique codes and check-in,
vendors (prestataires) and rental items.

**Dépend de** : contacts, calendar, sales  
**Version** : 0.1.0

## Objets

| Classe | Champs |
|---|---|
| `Event` | name, venue, start, end, capacity, organiser, state, budget |
| `TicketType` | event, name, price, quota, sale_start, sale_end |
| `Ticket` | ticket_type, holder, code, state, checked_in_at, invoice |
| `EventVendor` | event, vendor, service, cost, confirmed |
| `RentalItem` | name, quantity_owned, price_per_day |
| `Rental` | item, customer, event, quantity, start_date, end_date, state |

## Règles de gestion

Module 59 Événementiel.

RG01 tickets are sold only for a published event, inside the type's sale window; RG02 tickets sold ≤ type
quota and ≤ event capacity overall; RG03 each ticket has a unique random code; check-in once, only on the
event's entity, a void or used ticket is refused; RG04 cancelling an event voids tickets and credits the
paid invoices; RG05 rentals: Σ quantities of overlapping rentals ≤ quantity owned; price = qty × days × price;
RG06 event P&L = ticket revenue − confirmed vendor costs.

## Services (interface publique)

- `publish()`
- `sell_tickets()`
- `check_in()`
- `cancel_event()`
- `item_available()`
- `rent()`
- `profit_and_loss()`

## Paramètres

Aucun.

## Droits

- `events.operate` : Exécuter les opérations métier du module (transitions, encaissements, clôtures)
- `events.view` : Consulter les données du module
- `events.manage` : Créer et modifier les fiches et référentiels du module

## Événements émis

- `show_event.published`
- `show_event.ticket_sold`
- `show_event.checked_in`

## API

CRUD sur `/api/v1/events/<objet>s` pour chaque classe (lecture `events.view`, écriture `events.manage` ; états, numéros et montants calculés non modifiables).

- `POST /api/v1/events/<Event>/<id>/publish` (`events.operate`)
- `POST /api/v1/events/<Event>/<id>/cancel` (`events.operate`)
- `POST /api/v1/events/<Event>/<id>/pnl` (`events.operate`)
- `POST /api/v1/events/<TicketType>/<id>/sell` (`events.operate`)
- `POST /api/v1/events/<Ticket>/<id>/check-in` (`events.operate`)

## Tests

`modules/events/tests/test_services.py`
