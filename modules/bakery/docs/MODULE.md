# 54 — Bakery and food production (`bakery`)

Module 54 Boulangerie / production alimentaire: recipes with yield, daily production plans,
production orders with lots and best-before dates, losses and unsold goods.

**Dépend de** : stock, pos  
**Version** : 0.1.0

## Objets

| Classe | Champs |
|---|---|
| `Recipe` | product, name, batch_yield, shelf_life_days, is_active |
| `RecipeIngredient` | recipe, product, quantity |
| `ProductionOrder` | recipe, date, batches, produced_quantity, lot, state |
| `LossRecord` | product, lot, date, quantity, reason |

## Règles de gestion

Module 54 Boulangerie.

RG01 production needs every ingredient in stock (batches × quantity per batch); RG02 producing consumes
the ingredients and enters the finished product in a lot `<date>-<order>` with best-before = date + shelf
life; RG03 a done order is locked; RG04 losses leave stock (kind loss) with a reason; RG05 the daily report
gives produced, sold (pos issues), lost and loss rate per product.

## Services (interface publique)

- `requirements()`
- `produce()`
- `record_loss()`
- `daily_report()`

## Paramètres

Aucun.

## Droits

- `bakery.operate` : Exécuter les opérations métier du module (transitions, encaissements, clôtures)
- `bakery.view` : Consulter les données du module
- `bakery.manage` : Créer et modifier les fiches et référentiels du module

## Événements émis

- `bakery.produced`
- `bakery.loss_recorded`

## API

CRUD sur `/api/v1/bakery/<objet>s` pour chaque classe (lecture `bakery.view`, écriture `bakery.manage` ; états, numéros et montants calculés non modifiables).

- `POST /api/v1/bakery/<ProductionOrder>/<id>/produce` (`bakery.operate`)

## Tests

`modules/bakery/tests/test_services.py`
