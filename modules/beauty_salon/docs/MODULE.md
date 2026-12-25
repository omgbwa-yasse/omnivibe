# 57 — Beauty salon and spa (`beauty_salon`)

Module 57 Salon de beauté / spa: treatments (linked to bookable services), staff with commission rates,
prepaid packages (n sessions), visits and commissions.

**Dépend de** : appointments, sales, pos  
**Version** : 0.1.0

## Objets

| Classe | Champs |
|---|---|
| `Treatment` | service, product, category |
| `Stylist` | provider, commission_percent |
| `Package` | name, treatment, sessions, price, validity_days |
| `PackageBalance` | customer, package, remaining, expires_on |
| `Visit` | appointment, stylist, amount, paid_with_package, commission, date |

## Règles de gestion

Module 57 Salon de beauté / spa.

RG01 bookings go through 11 Rendez-vous (availability, overlap); RG02 completing a visit consumes one session
of a valid package for that treatment if the customer has one, otherwise it is paid at the till (20);
RG03 commission = treatment price × stylist rate (also when paid by package); RG04 selling a package
invoices it and opens a balance valid P days; RG05 commission report per stylist and period.

## Services (interface publique)

- `book()`
- `sell_package()`
- `complete_visit()`
- `commissions()`

## Paramètres

Aucun.

## Droits

- `beauty_salon.operate` : Exécuter les opérations métier du module (transitions, encaissements, clôtures)
- `beauty_salon.view` : Consulter les données du module
- `beauty_salon.manage` : Créer et modifier les fiches et référentiels du module

## Événements émis

- `beauty.visit_completed`
- `beauty.package_sold`

## API

CRUD sur `/api/v1/beauty_salon/<objet>s` pour chaque classe (lecture `beauty_salon.view`, écriture `beauty_salon.manage` ; états, numéros et montants calculés non modifiables).


## Tests

`modules/beauty_salon/tests/test_services.py`
