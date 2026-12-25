# API REST — module property_rental

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/property_rental/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Biens | `property_rental/properties` | city, code, entity_id, id, mandate_id, name, owner_id, parent_id, status, type_id | — | — |
| Équipements | `property_rental/equipment` | condition, entity_id, id, name, property_id | — | — |
| Baux | `property_rental/leases` | contract_id, entity_id, guarantor_id, id, index_series_id, kind, number, property_id, start_date, status, tenant_id | activate, give_notice, end, cancel | index, issue_rent_call, receive_payment, settle_charges, deduct_degradations, refund_deposit |
| Garanties | `property_rental/guarantees` | entity_id, guarantor_id, id, kind, lease_id | — | — |
| Révisions de loyer | `property_rental/revisions` | entity_id, id, lease_id | — | — |
| États des lieux | `property_rental/inspections` | entity_id, id, kind, lease_id | — | sign, copy_entry_items |
| Éléments d'état des lieux | `property_rental/inspection-items` | entity_id, id, inspection_id, state | — | — |
| Retenues sur dépôt | `property_rental/deposit-deductions` | entity_id, id, item_id, lease_id | — | — |
| Appels de loyer et quittances | `property_rental/rent-calls` | due_date, entity_id, id, invoice_id, kind, label, lease_id, period_start, status | — | pay, cancel_call |
| Encaissements | `property_rental/payments` | date, entity_id, id, lease_id, method, number | — | — |
| Lettrage | `property_rental/allocations` | call_id, entity_id, id, payment_id | — | — |
| Relances | `property_rental/reminders` | call_id, entity_id, fee_call_id, id, level_id | — | — |
| Mandats de gestion | `property_rental/mandates` | entity_id, id, number, owner_id, state | — | build_statement, end_mandate |
| Relevés de gérance | `property_rental/statements` | entity_id, id, mandate_id, number, period_start, status | validate, pay | — |
| Lignes de relevé | `property_rental/statement-lines` | entity_id, id, kind, label, property_id, statement_id | — | — |
| Incidents et travaux | `property_rental/incidents` | description, entity_id, equipment_id, id, lease_id, property_id, status, supplier_id, title, urgency | start, close, cancel | — |
| Dépenses de charges | `property_rental/expenses` | entity_id, id, label, property_id, supplier_id, type_id | — | — |
| Régularisations de charges | `property_rental/settlements` | call_id, entity_id, id, lease_id, state, year | — | — |
| Types de biens | `property_rental/property-types` | code, entity_id, id, is_active, name | — | — |
| Types de charges | `property_rental/charge-types` | code, entity_id, id, name | — | — |
| Niveaux de relance | `property_rental/reminder-levels` | code, entity_id, id, name | — | — |
| Indices de révision | `property_rental/index-series` | code, entity_id, id, name | — | — |
| Valeurs d'indice | `property_rental/index-values` | entity_id, id, series_id | — | — |

## Événements émis

- `property_rental.charges.settled`
- `property_rental.deposit.refund_overdue`
- `property_rental.deposit.refunded`
- `property_rental.incident.closed`
- `property_rental.lease.activated`
- `property_rental.lease.ended`
- `property_rental.lease.ending`
- `property_rental.lease.notice_given`
- `property_rental.payment.received`
- `property_rental.reminder.sent`
- `property_rental.rent.paid`
- `property_rental.rent.revised`
- `property_rental.rent_call.issued`
- `property_rental.statement.paid`
- `property_rental.statement.validated`
