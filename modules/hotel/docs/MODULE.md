# 46 — Hotel (`hotel`)

Module 46 Hôtel: room types and rates, rooms with housekeeping status, reservations, stays (folio
charges), check-in / check-out, housekeeping tasks.

**Dépend de** : contacts, sales  
**Version** : 0.1.0

## Objets

| Classe | Champs |
|---|---|
| `RoomType` | code, name, capacity, nightly_rate |
| `Room` | number, room_type, floor, housekeeping, occupied |
| `Reservation` | number, guest, room_type, room, arrival, departure, adults, children, rate, channel, state, invoice |
| `FolioCharge` | reservation, date, label, amount |
| `HousekeepingTask` | room, date, kind, done |

## Règles de gestion

Module 46 Hôtel.

RG01 departure > arrival; guests ≤ room type capacity; RG02 a room type is bookable while its confirmed or
in-house reservations overlapping the stay stay below its number of rooms; RG03 check-in only on/after the
arrival date, assigns a clean, unoccupied room of the type (or the chosen one); RG04 folio charges only
while in house; RG05 check-out invoices nights × rate + tourist tax (P02 × nights × adults) + charges,
frees the room, marks it dirty and creates a departure housekeeping task; RG06 cleaning a room sets it clean.

## Services (interface publique)

- `free_rooms_count()`
- `reserve()`
- `check_in()`
- `add_charge()`
- `check_out()`
- `cancel()`
- `mark_clean()`
- `occupancy()`

## Paramètres

- **P01** `numbering.reservation_pattern` (template, défaut `RES-{ENTITY}-{YYYY}-{SEQ:5}`)
- **P02** `stay.tourist_tax_per_night` (decimal, défaut `0`)

## Droits

- `hotel.operate` : Exécuter les opérations métier du module (transitions, encaissements, clôtures)
- `hotel.view` : Consulter les données du module
- `hotel.manage` : Créer et modifier les fiches et référentiels du module

## Événements émis

- `hotel.reserved`
- `hotel.checked_in`
- `hotel.checked_out`
- `hotel.cancelled`

## API

CRUD sur `/api/v1/hotel/<objet>s` pour chaque classe (lecture `hotel.view`, écriture `hotel.manage` ; états, numéros et montants calculés non modifiables).

- `POST /api/v1/hotel/<Reservation>/<id>/check-in` (`hotel.operate`)
- `POST /api/v1/hotel/<Reservation>/<id>/check-out` (`hotel.operate`)
- `POST /api/v1/hotel/<Reservation>/<id>/cancel` (`hotel.operate`)
- `POST /api/v1/hotel/<Reservation>/<id>/charge` (`hotel.operate`)
- `POST /api/v1/hotel/<HousekeepingTask>/<id>/done` (`hotel.operate`)

## Tests

`modules/hotel/tests/test_services.py`
