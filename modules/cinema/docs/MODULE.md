# 111 — Cinema and theatre (`cinema`)

Module 111 Cinéma / salle de spectacle: halls with seat maps, shows (films, plays, concerts), screenings,
seat sales (tickets) and concessions through 20 Point de vente.

**Dépend de** : sales, pos  
**Version** : 0.1.0

## Objets

| Classe | Champs |
|---|---|
| `Hall` | name, rows, seats_per_row, disabled_seats, premium_rows |
| `Show` | title, kind, duration_minutes, rating |
| `Screening` | show, hall, start, end, price, premium_price, language, cancelled |
| `SeatTicket` | screening, seat, price, customer, pos_order, state |

## Règles de gestion

Module 111 Cinéma / salle de spectacle.

RG01 end = start + duration; screenings in one hall never overlap, cleaning time P01 included;
RG02 a seat exists in the hall map (row letter + number) and is not disabled; RG03 a seat is sold once per
screening (database constraint); premium rows use the premium price; RG04 sales and concessions are paid
at the till (20); RG05 a cancelled or past screening sells nothing; fill rate = seats sold / usable seats.

## Services (interface publique)

- `seat_map()`
- `schedule()`
- `free_seats()`
- `sell_seats()`
- `fill_rate()`

## Paramètres

- **P01** `screening.cleaning_minutes` (integer, défaut `15`)
- **P02** `booking.hold_minutes` (integer, défaut `10`)

## Droits

- `cinema.operate` : Exécuter les opérations métier du module (transitions, encaissements, clôtures)
- `cinema.view` : Consulter les données du module
- `cinema.manage` : Créer et modifier les fiches et référentiels du module

## Événements émis

- `cinema.screening_scheduled`
- `cinema.seats_sold`

## API

CRUD sur `/api/v1/cinema/<objet>s` pour chaque classe (lecture `cinema.view`, écriture `cinema.manage` ; états, numéros et montants calculés non modifiables).

- `POST /api/v1/cinema/<Screening>/<id>/free-seats` (`cinema.operate`)
- `POST /api/v1/cinema/<Screening>/<id>/fill-rate` (`cinema.operate`)

## Tests

`modules/cinema/tests/test_services.py`
