# API REST — module payments

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/payments/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Moyens de paiement | `payments/methods` | account_id, code, entity_id, is_active, kind, name | — | — |
| Paiements | `payments/payments` | batch_id, date, direction, entity_id, label, method_id, number, party_id, receipt_number, reference, source, source_ref, status | confirm, fail, cancel, void | refund, allocate, unallocate |
| Rattachements | `payments/allocations` | entity_id, label, payment_id, source, source_ref | — | — |
| Lots de paiements | `payments/batches` | entity_id, label, number, status | confirm, cancel | add, remove |

## Événements émis

- `payments.batch.cancelled`
- `payments.batch.confirmed`
- `payments.payment.cancelled`
- `payments.payment.confirmed`
- `payments.payment.failed`
- `payments.payment.refunded`
- `payments.payment.voided`
