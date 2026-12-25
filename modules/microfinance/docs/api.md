# API REST — module microfinance

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/microfinance/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Sociétaires | `microfinance/members` | branch_id, contact_id, entity_id, is_insider, kind, number, officer_id, sector_id, status | admit, suspend, reinstate, leave | position, subscribe_shares |
| Membres des groupes | `microfinance/group-members` | entity_id, group_id, member_id | — | — |
| Ayants droit | `microfinance/beneficiaries` | entity_id, member_id, name | — | — |
| Parts sociales | `microfinance/share-moves` | entity_id, kind, member_id | — | — |
| Comptes d'épargne | `microfinance/savings` | co_holder_id, entity_id, member_id, number, product_id, status | block, unblock, reactivate, close | deposit, withdraw, break_deposit |
| Opérations d'épargne | `microfinance/savings-transactions` | account_id, date, entity_id, kind, session_id | — | reverse |
| Ordres permanents | `microfinance/standing-orders` | account_id, entity_id, loan_id, status | suspend, resume, end | — |
| Journées de caisse | `microfinance/cash-sessions` | date, desk_id, entity_id, status, teller_id, validated_by_id | close, validate | — |
| Transferts de caisse | `microfinance/cash-transfers` | entity_id, from_session_id, status, to_desk_id, to_session_id | receive, cancel | — |
| Crédits | `microfinance/loans` | approved_by_id, branch_id, committee_decision_id, disbursement_account_id, entity_id, member_id, number, officer_id, product_id, purpose_type_id, status | submit, approve, reject, cancel, disburse, close, write_off | repay, schedule, reschedule |
| Analyses de crédit | `microfinance/analyses` | entity_id, loan_id, opinion | — | — |
| Garanties | `microfinance/guarantees` | description, entity_id, guarantor_id, kind, loan_id, savings_account_id, status, type_id | release, realize | — |
| Comités de crédit | `microfinance/committees` | branch_id, entity_id, number, status | close | decide |
| Décisions du comité | `microfinance/decisions` | decision, entity_id, loan_id, session_id | — | — |
| Échéances | `microfinance/installments` | entity_id, loan_id | — | — |
| Remboursements | `microfinance/repayments` | channel, entity_id, kind, loan_id, session_id | — | reverse |
| Actions de recouvrement | `microfinance/recovery-actions` | entity_id, kind, loan_id, promise_kept | — | — |
| Restructurations | `microfinance/reschedulings` | entity_id, loan_id | — | — |
| Arrêtés des provisions | `microfinance/provision-runs` | entity_id, status | validate | compute |
| Lignes de provision | `microfinance/provision-lines` | entity_id, loan_class, loan_id, restructured, run_id | — | — |
| Agences | `microfinance/branches` | code, entity_id, is_active, manager_id, name | — | portfolio, aging |
| Guichets | `microfinance/cash-desks` | branch_id, code, entity_id, is_active, name | — | — |
| Produits d'épargne | `microfinance/savings-products` | code, entity_id, is_active, kind, name | — | — |
| Produits de crédit | `microfinance/loan-products` | code, entity_id, frequency, is_active, method, name | — | — |
| Secteurs d'activité | `microfinance/sectors` | code, entity_id, is_active, name | — | — |
| Objets de crédit | `microfinance/loan-purposes` | code, entity_id, is_active, name, sector_id | — | — |
| Types de garantie | `microfinance/guarantee-types` | behaviour, code, entity_id, is_active, name | — | — |
| Schémas comptables | `microfinance/accounting-rules` | code, entity_id, is_active, name, operation | — | — |

## Événements émis

- `microfinance.cash.closed`
- `microfinance.cash.validated`
- `microfinance.committee.closed`
- `microfinance.guarantee.realized`
- `microfinance.guarantee.released`
- `microfinance.loan.approved`
- `microfinance.loan.closed`
- `microfinance.loan.disbursed`
- `microfinance.loan.overdue`
- `microfinance.loan.rejected`
- `microfinance.loan.repaid`
- `microfinance.loan.rescheduled`
- `microfinance.loan.submitted`
- `microfinance.loan.written_off`
- `microfinance.member.admitted`
- `microfinance.member.left`
- `microfinance.provisions.validated`
- `microfinance.savings.closed`
- `microfinance.savings.dormant`
- `microfinance.savings.posted`
