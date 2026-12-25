# 79 — Memberships (`memberships`)

Module 79 Adhésions et cotisations: membership categories, members with card numbers, dues per period.

**Dépend de** : contacts  
**Version** : 0.1.0

## Objets

| Classe | Champs |
|---|---|
| `MembershipCategory` | code, name, dues_amount, period_months, min_age, max_age |
| `Member` | contact, category, number, birth_date, joined_on, paid_until, state |
| `Dues` | member, period_start, period_end, amount, paid_on, method |

## Règles de gestion

Module 79 Adhésions. Public interface: join(...), pay_dues(member, ...), is_in_good_standing(member, on=).

RG01 one membership per contact and entity; RG02 the category's age limits are checked at joining;
RG03 dues extend `paid_until` by the category period from the later of today and the current end;
RG04 a member is in good standing while paid_until + grace (P02) is not past; lapse_overdue() lapses the others.

## Services (interface publique)

- `age_on()`
- `join()`
- `pay_dues()`
- `is_in_good_standing()`
- `lapse_overdue()`

## Paramètres

- **P01** `numbering.member_pattern` (template, défaut `M-{ENTITY}-{SEQ:5}`)
- **P02** `dues.grace_days` (integer, défaut `30`)

## Droits

- `memberships.operate` : Exécuter les opérations métier du module (transitions, encaissements, clôtures)
- `memberships.view` : Consulter les données du module
- `memberships.manage` : Créer et modifier les fiches et référentiels du module

## Événements émis

- `member.joined`
- `member.dues_paid`
- `member.lapsed`

## API

CRUD sur `/api/v1/memberships/<objet>s` pour chaque classe (lecture `memberships.view`, écriture `memberships.manage` ; états, numéros et montants calculés non modifiables).

- `POST /api/v1/memberships/<Member>/<id>/pay-dues` (`memberships.operate`)

## Tests

`modules/memberships/tests/test_services.py`
