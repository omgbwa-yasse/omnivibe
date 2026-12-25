# 55 — Fuel station (`fuel_station`)

Module 55 Station-service: tanks (each a stock warehouse), pumps and nozzles, team shifts with index
readings, dip measurements and deliveries.

**Dépend de** : stock, pos  
**Version** : 0.1.0

## Objets

| Classe | Champs |
|---|---|
| `Tank` | code, product, warehouse, capacity, alert_level |
| `Pump` | code, tank, current_index, is_active |
| `Shift` | team, attendant, started_at, ended_at, state, cash_declared, amount_due, shortage, invoice |
| `PumpReading` | shift, pump, opening_index, closing_index, unit_price, litres, amount |
| `TankDip` | tank, measured_at, measured_volume, book_volume, variance |
| `Delivery` | tank, supplier, date, volume, unit_cost, delivery_note |

## Règles de gestion

Module 55 Station-service.

RG01 a pump belongs to one open shift at a time; the opening index is the pump's current index;
RG02 at closing, closing index ≥ opening index; litres = closing − opening; amount = litres × price;
RG03 litres sold leave the tank (stock issue) and the shift is invoiced to "client comptoir" via 17 Ventes;
RG04 cash shortage = declared cash − amount due; RG05 a delivery never exceeds the tank's free capacity;
RG06 a dip compares measured with book volume; |variance| > P01 % of book volume emits fuel.tank_variance.

## Services (interface publique)

- `open_shift()`
- `close_shift()` — `closing` = {pump_id: closing_index}.
- `receive_delivery()`
- `record_dip()`
- `low_tanks()`

## Paramètres

- **P01** `tank.variance_alert_percent` (decimal, défaut `0.5`)

## Droits

- `fuel_station.operate` : Exécuter les opérations métier du module (transitions, encaissements, clôtures)
- `fuel_station.view` : Consulter les données du module
- `fuel_station.manage` : Créer et modifier les fiches et référentiels du module

## Événements émis

- `fuel.shift_closed`
- `fuel.tank_variance`
- `fuel.delivery_received`

## API

CRUD sur `/api/v1/fuel_station/<objet>s` pour chaque classe (lecture `fuel_station.view`, écriture `fuel_station.manage` ; états, numéros et montants calculés non modifiables).

- `POST /api/v1/fuel_station/<Shift>/<id>/close` (`fuel_station.operate`)

## Tests

`modules/fuel_station/tests/test_services.py`
