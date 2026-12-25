# 91 — Car dealership (`car_dealer`)

Module 91 Concessionnaire auto: vehicles (new and used) by VIN, test drives, trade-ins, financing,
vehicle sales.

**Dépend de** : contacts, sales, stock  
**Version** : 0.1.0

## Objets

| Classe | Champs |
|---|---|
| `Vehicle` | vin, make, model, year, mileage, condition, colour, purchase_cost, list_price, state |
| `TestDrive` | vehicle, customer, start, end, licence_number, state, feedback |
| `TradeIn` | customer, vin, make, model, year, mileage, valuation, state, stock_vehicle |
| `VehicleSale` | vehicle, customer, price, trade_in, down_payment, lender, months, annual_rate, monthly_payment, state, invoice |

## Règles de gestion

Module 91 Concessionnaire auto.

RG01 a test drive needs a vehicle in stock and a driving licence, without overlap for that vehicle;
RG02 an accepted trade-in enters stock as a used vehicle at its valuation; RG03 reserving a sale reserves the
vehicle (only from in stock); RG04 financed amount = price − trade-in − down payment; monthly payment by the
annuity formula M = P·r/(1−(1+r)^−n), r = annual rate/12 (P/n when the rate is 0);
RG05 delivery invoices the price (trade-in deducted on the invoice) and marks the vehicle sold;
RG06 cancelling a reservation frees the vehicle.

## Services (interface publique)

- `book_test_drive()`
- `accept_trade_in()`
- `monthly_payment()`
- `reserve()`
- `deliver()`
- `cancel()`

## Paramètres

Aucun.

## Droits

- `car_dealer.operate` : Exécuter les opérations métier du module (transitions, encaissements, clôtures)
- `car_dealer.view` : Consulter les données du module
- `car_dealer.manage` : Créer et modifier les fiches et référentiels du module

## Événements émis

- `car.test_drive_booked`
- `car.sold`
- `car.trade_in_accepted`

## API

CRUD sur `/api/v1/car_dealer/<objet>s` pour chaque classe (lecture `car_dealer.view`, écriture `car_dealer.manage` ; états, numéros et montants calculés non modifiables).

- `POST /api/v1/car_dealer/<TradeIn>/<id>/accept` (`car_dealer.operate`)
- `POST /api/v1/car_dealer/<VehicleSale>/<id>/deliver` (`car_dealer.operate`)
- `POST /api/v1/car_dealer/<VehicleSale>/<id>/cancel` (`car_dealer.operate`)

## Tests

`modules/car_dealer/tests/test_services.py`
