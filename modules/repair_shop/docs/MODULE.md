# 115 — Repair workshop (`repair_shop`)

Module 115 Atelier de réparation (phones, electronics, appliances): repair tickets, diagnosis and quote,
customer approval, parts used from stock (19), labour, delivery and repair warranty.

**Dépend de** : contacts, sales, stock  
**Version** : 0.1.0

## Objets

| Classe | Champs |
|---|---|
| `RepairTicket` | number, customer, device_type, brand, model, serial_number, reported_issue, accessories, condition_notes, received_at, diagnosis, labour, under_warranty_of, warranty_until, state, invoice |
| `PartLine` | ticket, product, quantity, unit_price, consumed |

## Règles de gestion

Module 115 Atelier de réparation.

RG01 reception numbers the ticket; when the same serial number had a repair delivered whose warranty
(P02 days) is still running, the new ticket is linked to it and will be free; RG02 diagnosis records the
diagnosis, labour and parts (catalogue prices) and waits for approval; RG03 approval required before
consuming parts; refusal → device returned with only the diagnosis fee P03 (if any); RG04 repairing consumes
the parts from stock (19); RG05 delivery invoices labour + parts (0 under warranty), sets warranty until
= delivery + P02 days; RG06 an unrepairable device is returned with the diagnosis fee.

## Services (interface publique)

- `warranty_source()`
- `receive()`
- `diagnose()`
- `quote_total()`
- `approve()`
- `refuse()`
- `repair()`
- `deliver()`

## Paramètres

- **P01** `numbering.ticket_pattern` (template, défaut `REP-{ENTITY}-{YYYY}-{SEQ:5}`)
- **P02** `warranty.days` (integer, défaut `90`)
- **P03** `diagnosis.fee` (decimal, défaut `0`)

## Droits

- `repair_shop.operate` : Exécuter les opérations métier du module (transitions, encaissements, clôtures)
- `repair_shop.view` : Consulter les données du module
- `repair_shop.manage` : Créer et modifier les fiches et référentiels du module

## Événements émis

- `repair.received`
- `repair.quote_approved`
- `repair.delivered`

## API

CRUD sur `/api/v1/repair_shop/<objet>s` pour chaque classe (lecture `repair_shop.view`, écriture `repair_shop.manage` ; états, numéros et montants calculés non modifiables).

- `POST /api/v1/repair_shop/<RepairTicket>/<id>/approve` (`repair_shop.operate`)
- `POST /api/v1/repair_shop/<RepairTicket>/<id>/refuse` (`repair_shop.operate`)
- `POST /api/v1/repair_shop/<RepairTicket>/<id>/repair` (`repair_shop.operate`)
- `POST /api/v1/repair_shop/<RepairTicket>/<id>/deliver` (`repair_shop.operate`)
- `POST /api/v1/repair_shop/<RepairTicket>/<id>/quote` (`repair_shop.operate`)

## Tests

`modules/repair_shop/tests/test_services.py`
