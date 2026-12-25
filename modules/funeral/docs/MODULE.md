# 114 — Funeral services (`funeral`)

Module 114 Pompes funèbres: deceased files, family contact, catalogue of services (coffin, transport,
mortuary care, morgue days…), ceremonies in rooms or places, pre-need plans (76 Contrats).

**Dépend de** : contacts, sales, contracts  
**Version** : 0.1.0

## Objets

| Classe | Champs |
|---|---|
| `DeceasedFile` | number, deceased_name, birth_date, death_date, death_place, death_certificate_ref, family_contact, pre_need_contract, state, invoice |
| `FileService` | file, product, quantity, unit_price |
| `CeremonyPlace` | name, capacity |
| `Ceremony` | file, kind, place, external_place, start, end, officiant |

## Règles de gestion

Module 114 Pompes funèbres.

RG01 a file needs the family contact and the date of death (not in the future); numbered at opening;
RG02 a service is priced from the catalogue unless overridden; RG03 ceremonies in one of our places never
overlap (gap P02 included); end after start; RG04 invoicing to the family: an active pre-need contract (76)
pays first, up to its remaining amount (consumed on the contract, shown as a payment), the family pays the
rest; RG05 an invoiced file is locked (no more services); closing needs the invoice fully paid.

## Services (interface publique)

- `open_file()`
- `add_service()`
- `schedule_ceremony()`
- `invoice()`
- `close()`

## Paramètres

- **P01** `numbering.file_pattern` (template, défaut `PF-{ENTITY}-{YYYY}-{SEQ:4}`)
- **P02** `ceremony.min_gap_minutes` (integer, défaut `60`)

## Droits

- `funeral.operate` : Exécuter les opérations métier du module (transitions, encaissements, clôtures)
- `funeral.view` : Consulter les données du module
- `funeral.manage` : Créer et modifier les fiches et référentiels du module

## Événements émis

- `funeral.file_opened`
- `funeral.ceremony_scheduled`
- `funeral.invoiced`

## API

CRUD sur `/api/v1/funeral/<objet>s` pour chaque classe (lecture `funeral.view`, écriture `funeral.manage` ; états, numéros et montants calculés non modifiables).

- `POST /api/v1/funeral/<DeceasedFile>/<id>/invoice` (`funeral.operate`)
- `POST /api/v1/funeral/<DeceasedFile>/<id>/close` (`funeral.operate`)

## Tests

`modules/funeral/tests/test_services.py`
