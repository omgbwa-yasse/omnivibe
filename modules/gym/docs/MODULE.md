# 58 — Gym (`gym`)

Module 58 Salle de sport: access cards, access log (turnstile), coaches, group classes and bookings.
Rights come from 75 Abonnements (plan access tags) or 79 Adhésions (members in good standing).

**Dépend de** : subscriptions, memberships  
**Version** : 0.1.0

## Objets

| Classe | Champs |
|---|---|
| `AccessCard` | contact, code, is_active |
| `AccessLog` | card_code, contact, at, granted, reason |
| `Coach` | contact, specialties |
| `GymClass` | name, coach, start, duration_minutes, capacity, room, cancelled |
| `ClassBooking` | gym_class, contact, state |

## Règles de gestion

Module 58 Salle de sport.

RG01 access is granted to an active card whose holder has an active subscription carrying the access tag
(P01) or is a member in good standing; every attempt is logged with its reason; RG02 anti-passback: a second
entry within P02 minutes is refused; RG03 class booking requires access rights, one booking per person,
beyond capacity → waiting list; RG04 a cancellation promotes the first waiting booking.

## Services (interface publique)

- `has_rights()`
- `check_access()`
- `book_class()`
- `cancel_booking()`
- `attendance_stats()`

## Paramètres

- **P01** `access.tag` (text, défaut `gym`)
- **P02** `access.antipassback_minutes` (integer, défaut `0`)

## Droits

- `gym.operate` : Exécuter les opérations métier du module (transitions, encaissements, clôtures)
- `gym.view` : Consulter les données du module
- `gym.manage` : Créer et modifier les fiches et référentiels du module

## Événements émis

- `gym.access_granted`
- `gym.access_denied`
- `gym.class_booked`

## API

CRUD sur `/api/v1/gym/<objet>s` pour chaque classe (lecture `gym.view`, écriture `gym.manage` ; états, numéros et montants calculés non modifiables).

- `POST /api/v1/gym/<ClassBooking>/<id>/cancel` (`gym.operate`)
- `POST /api/v1/gym/<AccessCard>/<id>/check` (`gym.operate`)

## Tests

`modules/gym/tests/test_services.py`
