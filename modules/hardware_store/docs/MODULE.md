# 56 — Hardware store (`hardware_store`)

Module 56 Quincaillerie / matériaux: units of sale (bag, tonne, metre…) converted to the stock unit,
quantity price tiers (retail / wholesale), customer credit accounts with limits.

**Dépend de** : sales, stock, pos  
**Version** : 0.1.0

## Objets

| Classe | Champs |
|---|---|
| `SaleUnit` | product, name, factor, price |
| `PriceTier` | product, min_quantity, unit_price |
| `CreditAccount` | customer, limit, max_days, blocked |

## Règles de gestion

Module 56 Quincaillerie.

RG01 a quantity in a sale unit is converted to stock units (× factor); RG02 price: the sale unit's own price
if set, else the best quantity tier reached, else the product price; RG03 credit sales need a non-blocked
account and outstanding + this sale ≤ limit; overdue invoices (> max days) block new credit;
RG04 repayments settle the oldest invoices first.

## Services (interface publique)

- `line_for()`
- `outstanding()`
- `sell()` — `items` = [{product, quantity, unit?: SaleUnit}]; a {"method": "credit"} payment uses the account.
- `repay()`

## Paramètres

Aucun.

## Droits

- `hardware_store.operate` : Exécuter les opérations métier du module (transitions, encaissements, clôtures)
- `hardware_store.view` : Consulter les données du module
- `hardware_store.manage` : Créer et modifier les fiches et référentiels du module

## Événements émis

- `hardware.sale_done`
- `hardware.credit_repaid`

## API

CRUD sur `/api/v1/hardware_store/<objet>s` pour chaque classe (lecture `hardware_store.view`, écriture `hardware_store.manage` ; états, numéros et montants calculés non modifiables).

- `POST /api/v1/hardware_store/<CreditAccount>/<id>/repay` (`hardware_store.operate`)

## Tests

`modules/hardware_store/tests/test_services.py`
