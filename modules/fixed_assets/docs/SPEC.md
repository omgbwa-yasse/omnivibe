# Module 30 — Immobilisations (`fixed_assets`)

Requires: 25 Comptabilité (configured). Postings go through `accounting.post_entry` only; the analytic module (119)
then distributes the depreciation expense through its own rules.

## Objects
- **Category** (T1): asset, accumulated depreciation, expense, disposal value and disposal proceeds accounts; method
  and default life. Delivered from the country pack accounts (cm: 21, 23, 244, 245 / 28 / 68 / 81 / 82), only when
  the accounts exist; installed when module 25 installs its chart, or on first read.
- **Asset**: inventory number `IMM-YYYY-NNNN` (P05), cost, residual value, revaluation, method, life, location,
  person responsible, analytic section, components (`parent`, one level).
- **DepreciationLine**: one line a year: amount, accumulated, net book value, planned / posted, entry number.
- **Revaluation**, **Inventory** and **Count** (pending / found / damaged / missing).

## Rules
| Code | Rule |
|------|------|
| RG01 | A draft is freely editable and deletable; in service, only descriptive fields change. |
| RG02 | Plan from the in-service date: straight-line pro rata temporis on the P01 basis (360 days by default), or declining balance with the P02 coefficients (3–4 / 5–6 / >6 years), switching to straight-line when larger; the last year takes the remainder. |
| RG03 | Posted lines are frozen; planned lines are recomputed from the posted accumulation (after a revaluation). |
| RG04 | Depreciation entry: debit expense account, credit accumulated depreciation, journal P03; idempotent per line. |
| RG05 | Disposal: past years posted, current year pro rata up to the disposal date, then one entry (debit accumulated depreciation and disposal value, credit gross value; debit counterpart and credit proceeds for a sale). Gain or loss = price − net book value. Scrapping needs a reason. |
| RG06 | A main asset is disposed after its components. |
| RG07 | Revaluation at the start of a date: difference with the net book value to the P04 account, plan recomputed. |
| RG08 | Closing an inventory marks the unchecked assets missing and records the locations seen. |

## Settings
P01 `depreciation.day_basis` (360) · P02 `declining.coefficients` (1.5,2,2.5) · P03 `journal.code` (OD) ·
P04 `revaluation.account` (106) · P05 `numbering.prefix` (IMM). Checks: C01 category with existing accounts
(blocking), C02 revaluation account exists (the cm pack has no 106: set P04 or add the account).

## Events
asset.in_service, asset.depreciation_posted, asset.disposed, asset.revalued, asset_inventory.closed.

## API (/api/v1/fixed-assets)
`categories` (GET, POST), `categories/<id>` (PATCH), `assets` (GET, POST), `assets/<id>` (GET, PATCH, DELETE),
`assets/<id>/(in-service|dispose|scrap|revalue)`, `depreciation` (POST until), `register?year=`, `inventories`
(GET, POST), `inventories/<id>` (GET), `inventories/<id>/close`, `counts/<id>` (PATCH).

## Screens
`/fixed-assets` (assets by state, search), `/fixed-assets/<id>` (plan, sale, scrapping, revaluation, components),
`/fixed-assets/register` (R01 by category, post depreciation), `/fixed-assets/inventories` and
`/fixed-assets/inventories/<id>` (counting sheet, "to check" first), `/fixed-assets/categories`.

## Tests
`modules/fixed_assets/tests/test_fixed_assets.py`: 12 tests (defaults, RG01–RG08 with figures, register, rights, API).
