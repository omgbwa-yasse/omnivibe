# 110 — Sports club and federation (`sports_club`)

Module 110 Club sportif / fédération: seasons, age categories, licences (members of 79 Adhésions),
teams and rosters, competitions, matches and results, standings.

**Dépend de** : calendar, memberships  
**Version** : 0.1.0

## Objets

| Classe | Champs |
|---|---|
| `Season` | name, start_date, end_date |
| `AgeCategory` | code, name, min_age, max_age |
| `Licence` | member, season, category, number, medical_certificate_date |
| `Team` | name, season, category, coach, external |
| `Competition` | name, season |
| `Match` | competition, home, away, kickoff, venue, home_score, away_score, state |

## Règles de gestion

Module 110 Club sportif / fédération.

RG01 a licence needs a member in good standing (79) and is issued once per season; RG02 the category
follows the age on 1 January of the season start year; RG03 a player joins a team of their category and
season only; RG04 a team plays at most one match per day; home ≠ away; RG05 results only for scheduled
matches; standings: win P02, draw P03, then goal difference, goals for.

## Services (interface publique)

- `category_for()`
- `issue_licence()`
- `add_player()`
- `schedule()`
- `record_result()`
- `standings()`

## Paramètres

- **P01** `numbering.licence_pattern` (template, défaut `LIC-{ENTITY}-{YYYY}-{SEQ:5}`)
- **P02** `standings.points_win` (integer, défaut `3`)
- **P03** `standings.points_draw` (integer, défaut `1`)

## Droits

- `sports_club.operate` : Exécuter les opérations métier du module (transitions, encaissements, clôtures)
- `sports_club.view` : Consulter les données du module
- `sports_club.manage` : Créer et modifier les fiches et référentiels du module

## Événements émis

- `club.licence_issued`
- `club.match_scheduled`
- `club.match_played`

## API

CRUD sur `/api/v1/sports_club/<objet>s` pour chaque classe (lecture `sports_club.view`, écriture `sports_club.manage` ; états, numéros et montants calculés non modifiables).

- `POST /api/v1/sports_club/<Match>/<id>/result` (`sports_club.operate`)
- `POST /api/v1/sports_club/<Competition>/<id>/standings` (`sports_club.operate`)

## Tests

`modules/sports_club/tests/test_services.py`
