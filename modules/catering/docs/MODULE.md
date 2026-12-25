# 94 — Catering (`catering`)

Module 94 Traiteur: event quotes per guest, menus, equipment rental (plates, tents…) with availability,
production sheet, delivery and return of equipment.

**Dépend de** : calendar, sales, stock  
**Version** : 0.1.0

## Objets

| Classe | Champs |
|---|---|
| `Equipment` | name, quantity_owned, rental_price, replacement_price |
| `EventQuote` | customer, event_name, event_date, address, guests, state, deposit_percent, total, sales_quote, deposit_invoice |
| `QuoteMenuLine` | quote, product, per_guest, unit_price |
| `EquipmentBooking` | quote, equipment, quantity, returned |

## Règles de gestion

Module 94 Traiteur.

RG01 quote total = Σ guests × portions per guest × price + Σ equipment × rental price; RG02 equipment
booked for a date never exceeds the quantity owned (other accepted/delivered quotes the same day);
RG03 acceptance issues a 17 Ventes quote and a deposit invoice (deposit %); RG04 production sheet =
portions per dish; RG05 delivery invoices the balance; RG06 at return, missing equipment is invoiced at
replacement price and the event is closed.

## Services (interface publique)

- `compute_total()`
- `available()`
- `accept()`
- `production_sheet()`
- `deliver()`
- `return_equipment()` — `returned` = {booking_id: quantity back}; the missing units are invoiced (RG06).

## Paramètres

Aucun.

## Droits

- `catering.operate` : Exécuter les opérations métier du module (transitions, encaissements, clôtures)
- `catering.view` : Consulter les données du module
- `catering.manage` : Créer et modifier les fiches et référentiels du module

## Événements émis

- `catering.quote_accepted`
- `catering.delivered`

## API

CRUD sur `/api/v1/catering/<objet>s` pour chaque classe (lecture `catering.view`, écriture `catering.manage` ; états, numéros et montants calculés non modifiables).

- `POST /api/v1/catering/<EventQuote>/<id>/accept` (`catering.operate`)
- `POST /api/v1/catering/<EventQuote>/<id>/deliver` (`catering.operate`)
- `POST /api/v1/catering/<EventQuote>/<id>/return-equipment` (`catering.operate`)
- `POST /api/v1/catering/<EventQuote>/<id>/production-sheet` (`catering.operate`)

## Tests

`modules/catering/tests/test_services.py`
