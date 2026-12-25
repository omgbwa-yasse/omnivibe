# 76 — Contracts (`contracts`)

Module 76 Contrats: typed contracts (T1) with parties, term, renewal, amendments and alerts.

**Dépend de** : contacts  
**Version** : 0.1.0

## Objets

| Classe | Champs |
|---|---|
| `ContractType` | code, name, default_months, auto_renew, notice_days |
| `Contract` | number, type, party, title, start_date, end_date, amount, periodicity, state, signed_on, terminated_on, termination_reason, consumed |
| `Amendment` | contract, date, description, new_end_date, new_amount |

## Règles de gestion

Module 76 Contrats. Public interface: sign, renew, terminate, amend, consume(contract, amount), expiring().

RG01 an end date follows the start date; RG02 only a draft is signed (number assigned);
RG03 renewal extends by the type's term; RG04 termination needs a reason; RG05 consumption never exceeds
the contract amount (prepaid contracts, e.g. funeral provision); RG06 expire_due() expires or renews
(tacit renewal) contracts past their end date.

## Services (interface publique)

- `sign()`
- `renew()`
- `terminate()`
- `amend()`
- `consume()`
- `expiring()`
- `expire_due()`

## Paramètres

- **P01** `numbering.contract_pattern` (template, défaut `CT-{ENTITY}-{YYYY}-{SEQ:4}`)
- **P02** `alerts.days_before_end` (integer, défaut `30`)

## Droits

- `contracts.operate` : Exécuter les opérations métier du module (transitions, encaissements, clôtures)
- `contracts.view` : Consulter les données du module
- `contracts.manage` : Créer et modifier les fiches et référentiels du module

## Événements émis

- `contract.signed`
- `contract.renewed`
- `contract.terminated`
- `contract.expiring`

## API

CRUD sur `/api/v1/contracts/<objet>s` pour chaque classe (lecture `contracts.view`, écriture `contracts.manage` ; états, numéros et montants calculés non modifiables).

- `POST /api/v1/contracts/<Contract>/<id>/sign` (`contracts.operate`)
- `POST /api/v1/contracts/<Contract>/<id>/renew` (`contracts.operate`)
- `POST /api/v1/contracts/<Contract>/<id>/terminate` (`contracts.operate`)
- `POST /api/v1/contracts/<Contract>/<id>/amend` (`contracts.operate`)

## Tests

`modules/contracts/tests/test_services.py`
