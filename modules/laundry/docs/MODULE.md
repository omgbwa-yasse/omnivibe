# 113 — Laundry and dry cleaning (`laundry`)

Module 113 Pressing / blanchisserie: service price list (per item type), deposits with tagged items,
item tracking through the workshop, pickup and claims.

**Dépend de** : contacts, sales, pos  
**Version** : 0.1.0

## Objets

| Classe | Champs |
|---|---|
| `LaundryService` | item_type, treatment, price, express_price, turnaround_hours |
| `Deposit` | number, customer, received_at, promised_at, express, state, total, advance, invoice |
| `DepositItem` | deposit, service, tag, description, defects, price, stage |
| `Claim` | item, description, compensation, state |

## Règles de gestion

Module 113 Pressing / blanchisserie.

RG01 reception numbers the deposit and tags each item `<number>-<n>`; promised date = now + the longest
turnaround (halved when express); price = service price or express price; RG02 items move received →
washing → ironing → done; the deposit becomes ready (laundry.ready) when every item is done; RG03 pickup only
when ready: invoice (17) the total, the advance and the payment at pickup settle it; RG04 deposits ready for
more than P02 days can be declared abandoned; RG05 claims on an item; accepted ones are credited.

## Services (interface publique)

- `receive()` — `items` = [{service, description?, defects?}].
- `advance_item()`
- `find_by_tag()`
- `pickup()`
- `abandon_overdue()`
- `settle_claim()`

## Paramètres

- **P01** `numbering.deposit_pattern` (template, défaut `PR-{ENTITY}-{YYYY}-{SEQ:5}`)
- **P02** `pickup.abandon_days` (integer, défaut `90`)

## Droits

- `laundry.operate` : Exécuter les opérations métier du module (transitions, encaissements, clôtures)
- `laundry.view` : Consulter les données du module
- `laundry.manage` : Créer et modifier les fiches et référentiels du module

## Événements émis

- `laundry.received`
- `laundry.ready`
- `laundry.picked_up`

## API

CRUD sur `/api/v1/laundry/<objet>s` pour chaque classe (lecture `laundry.view`, écriture `laundry.manage` ; états, numéros et montants calculés non modifiables).

- `POST /api/v1/laundry/<DepositItem>/<id>/advance` (`laundry.operate`)
- `POST /api/v1/laundry/<Deposit>/<id>/pickup` (`laundry.operate`)
- `POST /api/v1/laundry/<Claim>/<id>/settle` (`laundry.operate`)

## Tests

`modules/laundry/tests/test_services.py`
