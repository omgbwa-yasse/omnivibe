# 112 — Leisure park (`leisure_park`)

Module 112 Parc de loisirs: ticket types (day, child, family), dated tickets with codes, attractions with
capacity per cycle and height limit, virtual queues by time slot, annual passes (75 Abonnements).

**Dépend de** : sales, pos, subscriptions  
**Version** : 0.1.0

## Objets

| Classe | Champs |
|---|---|
| `ParkTicketType` | name, product, entries |
| `ParkTicket` | ticket_type, code, valid_on, entries_used, pos_order |
| `Attraction` | name, capacity_per_cycle, cycle_minutes, min_height_cm, is_open |
| `QueueEntry` | attraction, ticket_code, party_size, slot, state |
| `EntryLog` | code, at, granted, reason |

## Règles de gestion

Module 112 Parc de loisirs.

RG01 tickets are sold at the till (20) for a date, each with a unique code; RG02 park entry: a ticket valid
that day with entries left, or an access card whose holder has a subscription carrying tag P01 (annual pass);
every attempt is logged; RG03 an attraction's virtual queue gives the first slot (from now, by cycle) that
still has room (capacity per cycle), one active entry per code and attraction; RG04 the height limit is
checked at joining; RG05 estimated wait = slot − now.

## Services (interface publique)

- `sell()` — `items` = [{ticket_type, quantity}].
- `enter()`
- `join_queue()`
- `call_due()`
- `wait_minutes()`

## Paramètres

- **P01** `access.pass_tag` (text, défaut `park`)

## Droits

- `leisure_park.operate` : Exécuter les opérations métier du module (transitions, encaissements, clôtures)
- `leisure_park.view` : Consulter les données du module
- `leisure_park.manage` : Créer et modifier les fiches et référentiels du module

## Événements émis

- `park.ticket_sold`
- `park.entry`
- `park.queue_called`

## API

CRUD sur `/api/v1/leisure_park/<objet>s` pour chaque classe (lecture `leisure_park.view`, écriture `leisure_park.manage` ; états, numéros et montants calculés non modifiables).

- `POST /api/v1/leisure_park/<ParkTicket>/<id>/enter` (`leisure_park.operate`)
- `POST /api/v1/leisure_park/<Attraction>/<id>/call` (`leisure_park.operate`)

## Tests

`modules/leisure_park/tests/test_services.py`
