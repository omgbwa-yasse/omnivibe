# Module 29 — Budgets

Requires: 25 Comptabilité (configured). Optional: 119 Analytique (a line restricted to a section reads its actual from analytic lines).

## Objects
- **Budget**: year, period, kind (initial / amending), state draft → submitted → voted (or rejected) → superseded / closed.
- **BudgetLine**: code, label, kind (expense / income), start of account numbers, optional analytic section, voted amount.
- **Commitment**: reservation of credit on an expense line (open → consumed / released), flagged `over_budget` when it exceeds the available credit.
- **CreditTransfer**: move of credit between two expense lines (pending → done / rejected).

## Rules
| Code | Rule |
|------|------|
| RG01 | Lines are editable only while the budget is a draft. |
| RG02 | One budget in force per entity and year; the submitter cannot vote (SoD1); rejection needs a reason. |
| RG03 | Execution of a line: credit = voted ± done transfers; actual = posted entries on the accounts (debit − credit, sign reversed for income); available = credit − open commitments − actual. |
| RG04 | Commitment only on an expense line of the budget in force, dated within its period; control by P01 (none / warn / block). |
| RG05 | `budget.threshold_reached` is emitted once when a line crosses P02 % of its credit. |
| RG06 | Transfers between expense lines, within the available credit and P03 % of the voted credit; approved by someone else (SoD2). |
| RG07 | A commitment from another module is idempotent on (source, source_ref); release needs a reason. |
| F04 | Amending budget: copy of the budget in force from current credits; once voted, it supersedes it and takes over open commitments by line code. |

## Settings
P01 `control.mode` (warn) · P02 `alert.threshold_percent` (80) · P03 `transfer.max_percent` (100).

## Public interface
`services.check_available(entity_id, account, amount, date, section="")`, `commit(...)`, `consume(...)`, `release(...)`; `GET /api/v1/budgets/check`.

## Events
budget.submitted, budget.voted, budget.threshold_reached, budget.committed, budget.credit_transferred.

## API (/api/v1/budgets)
`GET|POST /budgets`, `GET /budgets/<id>`, `POST /budgets/<id>/(submit|vote|reject|amend|close)`, `POST /budgets/lines`, `PATCH|DELETE /budgets/lines/<id>`, `GET|POST /budgets/commitments`, `POST /budgets/commitments/<id>/(consume|release)`, `POST /budgets/transfers`, `POST /budgets/transfers/<id>/(approve|reject)`, `GET /budgets/check`.

## Screens
`/budgets` (list with execution), `/budgets/<id>` (lines and execution bars, vote, commitments, transfers, amending budget).

## Tests
`modules/budgets/tests/test_budgets.py`: 12 tests (SoD1, RG01–RG07, F04, rights, isolation, API).
