# API REST — module tontines

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/tontines/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Tontines | `tontines/tontines` | allocation, code, entity_id, name, previous_id, status | start, suspend, resume, close | report, compute_closing, renew, record_movement |
| Membres | `tontines/members` | contact_id, entity_id, guarantor_id, status, tontine_id | exclude, leave | pay_entry_fee, settle_debts |
| Bureau | `tontines/officers` | entity_id, member_id, role, tontine_id | — | — |
| Séances | `tontines/sessions` | beneficiary_id, entity_id, host_id, status, tontine_id | open, close | contribute, bid, record_attendance |
| Présences | `tontines/attendance` | entity_id, member_id, presence, session_id | — | — |
| Cotisations | `tontines/contributions` | entity_id, late, member_id, session_id | — | — |
| Amendes | `tontines/penalties` | entity_id, member_id, paid, session_id, tontine_id, type_id | — | pay, waive |
| Dettes | `tontines/debts` | entity_id, kind, member_id, session_id, status, tontine_id | to_guarantor | write_off |
| Enchères | `tontines/bids` | entity_id, member_id, session_id | — | — |
| Versements du lot | `tontines/payouts` | entity_id, member_id, paid_by_id, status | pay | — |
| Cessions de main | `tontines/hand-transfers` | entity_id, member_id, status, to_contact_id, tontine_id | approve, refuse | — |
| Échanges de rang | `tontines/rank-swaps` | entity_id, first_id, second_id, status, tontine_id | approve, refuse | — |
| Caisse | `tontines/fund` | entity_id, kind, label, member_id, session_id, tontine_id | — | — |
| Prêts de la caisse | `tontines/loans` | approved_by_id, entity_id, guarantor_id, member_id, status, tontine_id | approve, refuse, disburse, repay | repay_loan |
| Remboursements | `tontines/loan-repayments` | entity_id, loan_id | — | — |
| Aides | `tontines/aid` | entity_id, member_id, status, tontine_id, type_id | approve, refuse, pay | — |
| Clôture du cycle | `tontines/closure` | entity_id, member_id, tontine_id | — | — |
| Types d'amende | `tontines/penalty-types` | code, entity_id, is_active, name | — | — |
| Types d'aide | `tontines/aid-types` | code, entity_id, is_active, name | — | — |

## Événements émis

- `tontines.aid.paid`
- `tontines.hand.transferred`
- `tontines.loan.defaulted`
- `tontines.loan.disbursed`
- `tontines.member.excluded`
- `tontines.pot.paid`
- `tontines.session.beneficiary`
- `tontines.session.closed`
- `tontines.session.reminder`
- `tontines.tontine.closed`
- `tontines.tontine.started`
