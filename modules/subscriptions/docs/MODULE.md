# 75 — Subscriptions (`subscriptions`)

Module 75 Abonnements: plans, subscriptions billed periodically through Sales, renewals, cancellations.

**Dépend de** : contacts, sales  
**Version** : 0.1.0

## Objets

| Classe | Champs |
|---|---|
| `Plan` | code, name, price, period_months, trial_days, access_tags |
| `Subscription` | contact, plan, start_date, current_period_end, state, auto_renew, cancelled_on, cancel_reason, last_invoice |

## Règles de gestion

Module 75 Abonnements. Public interface: subscribe, renew, cancel, is_active(contact, tag, on=).

RG01 a plan with trial days starts in trial (no invoice); RG02 each paid period issues a sales invoice;
RG03 renew_due() renews auto-renew subscriptions whose period ended, otherwise suspends them;
RG04 a cancelled subscription keeps its access until the end of the paid period.

## Services (interface publique)

- `subscribe()`
- `renew()`
- `cancel()`
- `is_active()`
- `active_for()`
- `renew_due()`
- `ensure_active()`

## Paramètres

Aucun.

## Droits

- `subscriptions.operate` : Exécuter les opérations métier du module (transitions, encaissements, clôtures)
- `subscriptions.view` : Consulter les données du module
- `subscriptions.manage` : Créer et modifier les fiches et référentiels du module

## Événements émis

- `subscription.started`
- `subscription.renewed`
- `subscription.cancelled`

## API

CRUD sur `/api/v1/subscriptions/<objet>s` pour chaque classe (lecture `subscriptions.view`, écriture `subscriptions.manage` ; états, numéros et montants calculés non modifiables).

- `POST /api/v1/subscriptions/<Subscription>/<id>/renew` (`subscriptions.operate`)
- `POST /api/v1/subscriptions/<Subscription>/<id>/cancel` (`subscriptions.operate`)

## Tests

`modules/subscriptions/tests/test_services.py`
