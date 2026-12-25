# 60 — Travel agency (`travel_agency`)

Module 60 Agence de voyage: customer files (dossiers), travellers, bookings (flight, hotel, transfer,
visa, insurance) with supplier cost and selling price, package templates, issued tickets.

**Dépend de** : contacts, sales, purchases  
**Version** : 0.1.0

## Objets

| Classe | Champs |
|---|---|
| `TravelPackage` | name, destination, nights, price_per_person, components |
| `TravelFile` | number, customer, destination, departure_date, return_date, package, state, invoice |
| `TravelBooking` | file, kind, label, supplier, reference, start_date, cost, price, ticket_number, purchase_order |

## Règles de gestion

Module 60 Agence de voyage.

RG01 a file built from a package copies its components (price × travellers); RG02 margin = price − cost per
booking; confirmation refused if one booking's margin is below P02 % (unless forced); RG03 confirming
invoices the customer (17) and orders each supplier (18, one purchase order per supplier); RG04 flights need
a PNR before confirmation; RG05 cancellation credits the invoice and cancels unreceived supplier orders.

## Services (interface publique)

- `open_file()`
- `totals()`
- `confirm()`
- `cancel()`

## Paramètres

- **P01** `numbering.file_pattern` (template, défaut `DOS-{ENTITY}-{YYYY}-{SEQ:5}`)
- **P02** `margin.min_percent` (decimal, défaut `5`)

## Droits

- `travel_agency.operate` : Exécuter les opérations métier du module (transitions, encaissements, clôtures)
- `travel_agency.view` : Consulter les données du module
- `travel_agency.manage` : Créer et modifier les fiches et référentiels du module

## Événements émis

- `travel.file_confirmed`
- `travel.file_cancelled`

## API

CRUD sur `/api/v1/travel_agency/<objet>s` pour chaque classe (lecture `travel_agency.view`, écriture `travel_agency.manage` ; états, numéros et montants calculés non modifiables).

- `POST /api/v1/travel_agency/<TravelFile>/<id>/confirm` (`travel_agency.operate`)
- `POST /api/v1/travel_agency/<TravelFile>/<id>/cancel` (`travel_agency.operate`)
- `POST /api/v1/travel_agency/<TravelFile>/<id>/totals` (`travel_agency.operate`)

## Tests

`modules/travel_agency/tests/test_services.py`
