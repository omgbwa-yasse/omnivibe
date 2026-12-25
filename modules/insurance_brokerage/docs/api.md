# API REST — module insurance_brokerage

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/insurance_brokerage/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Polices | `insurance_brokerage/policies` | branch_id, client_id, entity_id, insurer_id, introducer_id, number, previous_id, status | issue, activate, suspend, expire, mark_renewed, cancel | collect, endorse, renew, issue_certificate, report |
| Garanties | `insurance_brokerage/covers` | coverage_id, entity_id, policy_id | — | — |
| Objets assurés | `insurance_brokerage/items` | description, entity_id, kind, policy_id | — | — |
| Avenants | `insurance_brokerage/endorsements` | description, entity_id, policy_id | — | — |
| Attestations | `insurance_brokerage/certificates` | entity_id, item_id, number, policy_id, status | cancel | — |
| Échéancier de prime | `insurance_brokerage/installments` | entity_id, policy_id | — | — |
| Encaissements | `insurance_brokerage/payments` | entity_id, policy_id | — | — |
| Bordereaux | `insurance_brokerage/remittances` | entity_id, insurer_id, number, status | send, settle | — |
| Commissions des apporteurs | `insurance_brokerage/introducer-commissions` | entity_id, introducer_id, policy_id, status | — | pay |
| Demandes de cotation | `insurance_brokerage/quotes` | branch_id, client_id, entity_id, number, status | accept, lose | compare, accept_offer |
| Offres | `insurance_brokerage/offers` | entity_id, insurer_id, quote_id | — | — |
| Mandats de courtage | `insurance_brokerage/mandates` | client_id, entity_id, status | revoke | — |
| Réclamations | `insurance_brokerage/complaints` | claim_id, client_id, entity_id, policy_id, status | acknowledge, answer, close | — |
| Sinistres | `insurance_brokerage/claims` | description, entity_id, item_id, number, policy_id, status | send, assess, settle, reject, close | receive_document, claim_payment |
| Pièces des sinistres | `insurance_brokerage/claim-documents` | claim_id, entity_id, type_id | — | — |
| Indemnités | `insurance_brokerage/claim-payments` | claim_id, direction, entity_id | — | — |
| Compagnies | `insurance_brokerage/insurers` | code, contact_id, entity_id, is_active | — | — |
| Conventions | `insurance_brokerage/commission-rates` | branch_id, entity_id, insurer_id | — | — |
| Apporteurs | `insurance_brokerage/introducers` | code, contact_id, entity_id, is_active | — | — |
| Branches | `insurance_brokerage/branches` | code, entity_id, is_active, name | — | — |
| Garanties types | `insurance_brokerage/coverages` | branch_id, code, entity_id, is_active, name | — | — |
| Pièces types | `insurance_brokerage/claim-document-types` | branch_id, code, entity_id, is_active, name | — | — |

## Événements émis

- `insurance_brokerage.claim.sent`
- `insurance_brokerage.claim.settled`
- `insurance_brokerage.complaint.answered`
- `insurance_brokerage.policy.activated`
- `insurance_brokerage.policy.cancelled`
- `insurance_brokerage.policy.expired`
- `insurance_brokerage.policy.issued`
- `insurance_brokerage.policy.suspended`
- `insurance_brokerage.remittance.sent`
