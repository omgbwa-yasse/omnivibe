# Module 28 — Paiements (`payments`), version 1.0 (refonte)

Requires: 27 Trésorerie, 9 Contacts. Optional: 121 Documents (receipt PDF). Built on `omni.vertical`
(generic resources, workflows, contract test); the generated parts of the manifest and `05-etats.md`,
`06-classes.md`, `api.md` come from `tools/sync_vertical.py payments`.

## What the refonte adds to 0.2
| Feature | Code |
|---------|------|
| A payment settles one or several documents (`PaymentAllocation`), total ≤ amount | F03, RG08 |
| Receipt number without gap (P02 `REC-{YYYY}-{SEQ:6}`) given at confirmation of a payment received; PDF | F08, RG09 |
| Void of a confirmed payment, with a reason, before any refund; its treasury movement is cancelled | F07, RG10 |
| Cash ceiling (P03, 0 = none; to be set by the country pack) | RG07 |
| Batches confirmed all together, all or nothing (`PaymentBatch`, P04 `LOT-{YYYY}-{SEQ:4}`) | F06 |
| Indicators (`dashboard.py`): to confirm, received and paid today, refunded this month, batches in preparation | R01–R05 |
| Treasury category used only when the entity has it (no failure on an entity without categories) | RG04 |

Kept: methods (T1) with treasury account, fee and limits (RG01, RG03); operator reference (RG02, RG05);
refunds (RG06); `payments_for` now counts the allocations too.

## States
Payment: pending → confirmed → refunded | voided; pending → failed | cancelled.
Batch: draft → confirmed | cancelled (pending payments released).

## Events
payments.payment.confirmed, .failed, .cancelled, .refunded, .voided; payments.batch.confirmed, .cancelled.

## API (/api/v1/payments)
Generic resources `methods`, `payments`, `allocations`, `batches` (list, detail, create, edit, workflow actions);
`payments/<id>/(confirm|fail|cancel|void|refund|allocate|unallocate)`, `batches/<id>/(confirm|cancel|add|remove)`,
`payments/<id>/receipt` (PDF).

## Screens
`/payments` (to confirm first, receipts, disbursements; receive / pay out forms), `/payments/<id>` (confirmation,
documents settled, receipt, refund, void), `/payments/batches` and `/payments/batches/<id>`; methods and
indicators stay on the generic screen `/apps/payments`.

## Tests
`modules/payments/tests/test_payments.py`: 13 tests (contract, defaults, RG01–RG10, batch all-or-nothing, API).
