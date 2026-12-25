# 53 — Training center (`training_center`)

Module 53 Centre de formation: training catalogue, trainers, sessions, registrations with waiting list,
attendance per day, assessment and certificates.

**Dépend de** : contacts, calendar, sales  
**Version** : 0.1.0

## Objets

| Classe | Champs |
|---|---|
| `TrainingProgram` | code, title, objectives, duration_hours, price, passing_score |
| `Trainer` | contact, specialties, daily_rate |
| `TrainingSession` | program, trainer, start_date, end_date, location, capacity, min_participants, price, state |
| `Registration` | session, trainee, payer, state, invoice, score |
| `AttendanceRecord` | registration, date, present |
| `Certificate` | registration, number, issued_on, attendance_percent, hours |

## Règles de gestion

Module 53 Centre de formation.

RG01 registrations are accepted only for planned/open sessions; beyond capacity they go to the waiting
list; RG02 a confirmed registration is invoiced (payer or trainee) via 17 Ventes; a cancellation frees a
seat and promotes the first waiting registration; RG03 a session starts only with the minimum participants;
RG04 attendance is recorded for days inside the session; RG05 at closing, a certificate is issued when
attendance ≥ P01 % and, if the program has a passing score, score ≥ that score.

## Services (interface publique)

- `register()`
- `cancel_registration()`
- `start()`
- `record_attendance()`
- `attendance_percent()`
- `close()`

## Paramètres

- **P01** `certificate.min_attendance_percent` (integer, défaut `80`)
- **P02** `numbering.certificate_pattern` (template, défaut `ATT-{ENTITY}-{YYYY}-{SEQ:5}`)

## Droits

- `training_center.operate` : Exécuter les opérations métier du module (transitions, encaissements, clôtures)
- `training_center.view` : Consulter les données du module
- `training_center.manage` : Créer et modifier les fiches et référentiels du module

## Événements émis

- `training_center.registered`
- `training_center.session_closed`
- `training_center.certificate_issued`

## API

CRUD sur `/api/v1/training_center/<objet>s` pour chaque classe (lecture `training_center.view`, écriture `training_center.manage` ; états, numéros et montants calculés non modifiables).

- `POST /api/v1/training_center/<TrainingSession>/<id>/start` (`training_center.operate`)
- `POST /api/v1/training_center/<TrainingSession>/<id>/attendance` (`training_center.operate`)
- `POST /api/v1/training_center/<TrainingSession>/<id>/close` (`training_center.operate`)
- `POST /api/v1/training_center/<Registration>/<id>/cancel` (`training_center.operate`)

## Tests

`modules/training_center/tests/test_services.py`
