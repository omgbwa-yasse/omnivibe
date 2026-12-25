# 11 — Appointments (`appointments`)

Module 11 Rendez-vous: bookable services, providers (people or rooms), weekly availability, bookings.

**Dépend de** : contacts, calendar  
**Version** : 0.1.0

## Objets

| Classe | Champs |
|---|---|
| `BookableService` | name, duration_minutes, price, product, is_active |
| `Provider` | name, user, is_active |
| `Availability` | provider, weekday, start, end |
| `Appointment` | contact, service, provider, start, end, state, notes, cancel_reason |

## Règles de gestion

Module 11 Rendez-vous. Public interface: book(...), confirm, complete, cancel, free_slots(...).

RG01 a booking falls inside the provider's weekly availability; RG02 no overlap with another active
appointment of the provider (buffer P02 included); RG03 booked at least P01 minutes ahead;
RG04 the provider offers the service; RG05 only future, not done appointments can be cancelled.

## Services (interface publique)

- `book()`
- `free_slots()`
- `confirm()`
- `complete()`
- `no_show()`
- `cancel()`

## Paramètres

- **P01** `booking.min_notice_minutes` (integer, défaut `0`)
- **P02** `booking.buffer_minutes` (integer, défaut `0`)

## Droits

- `appointments.operate` : Exécuter les opérations métier du module (transitions, encaissements, clôtures)
- `appointments.view` : Consulter les données du module
- `appointments.manage` : Créer et modifier les fiches et référentiels du module

## Événements émis

- `appointment.booked`
- `appointment.confirmed`
- `appointment.cancelled`
- `appointment.done`

## API

CRUD sur `/api/v1/appointments/<objet>s` pour chaque classe (lecture `appointments.view`, écriture `appointments.manage` ; états, numéros et montants calculés non modifiables).

- `POST /api/v1/appointments/<Appointment>/<id>/confirm` (`appointments.operate`)
- `POST /api/v1/appointments/<Appointment>/<id>/complete` (`appointments.operate`)
- `POST /api/v1/appointments/<Appointment>/<id>/no-show` (`appointments.operate`)
- `POST /api/v1/appointments/<Appointment>/<id>/cancel` (`appointments.operate`)

## Tests

`modules/appointments/tests/test_services.py`
