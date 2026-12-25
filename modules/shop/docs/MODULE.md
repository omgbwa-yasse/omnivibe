# 44 — Shop (`shop`)

Module 44 Boutique: variants (size, colour…), promotions, supplier catalogue, sales at the till.

**Dépend de** : sales, stock, pos  
**Version** : 0.1.0

## Objets

| Classe | Champs |
|---|---|
| `Attribute` | name, values |
| `Variant` | template, product, attributes, price_extra |
| `Promotion` | name, percent, start_date, end_date, min_quantity, is_active |
| `LoyaltyAccount` | customer, points |

## Règles de gestion

Module 44 Boutique.

RG01 a variant's price = template price + extra; its attribute set is unique per template;
RG02 the best active promotion of the day applies (product-specific or global, minimum quantity);
RG03 sales go through 20 Point de vente (stock, ticket, invoice); RG04 loyalty: 1 point per P01 currency
units spent, redeemable as a discount of 1 unit per point; RG05 reorder alerts come from 19 Stock rules.

## Services (interface publique)

- `create_variant()`
- `best_discount()`
- `sell()` — `items` = [{product, quantity}]: promotions (RG02) and loyalty (RG04) applied, then pos.checkout (RG03).

## Paramètres

- **P01** `loyalty.amount_per_point` (decimal, défaut `1000`)

## Droits

- `shop.operate` : Exécuter les opérations métier du module (transitions, encaissements, clôtures)
- `shop.view` : Consulter les données du module
- `shop.manage` : Créer et modifier les fiches et référentiels du module

## Événements émis

- `shop.sale_done`
- `shop.reorder_needed`

## API

CRUD sur `/api/v1/shop/<objet>s` pour chaque classe (lecture `shop.view`, écriture `shop.manage` ; états, numéros et montants calculés non modifiables).


## Tests

`modules/shop/tests/test_services.py`
