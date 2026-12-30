# API REST — module public_tenders

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/public_tenders/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Avis | `public_tenders/notices` | buyer_id, category, deadline, entity_id, id, number, opening_at, procedure, published_on, region, status, title | follow, ignore, cancel | answer |
| Lots | `public_tenders/lots` | code, entity_id, id, notice_id, title | — | — |
| Acheteurs | `public_tenders/buyers` | contact_id, entity_id, id, kind, name | — | import_notices |
| Alertes | `public_tenders/watches` | entity_id, id, is_active, name, user_id | — | — |
| Réponses | `public_tenders/bids` | asked_by_id, decided_at, decided_by_id, entity_id, id, loss_reason_id, manager_id, notice_id, number, opened_on, result_on, rules_id, status, submitted_at, title | ask, go, no_go, ready, reopen, submit, win, lose, cancel | check_file, fill_file, import_prices, apply_margin, build_package, open_prices |
| Grille de décision | `public_tenders/assessments` | bid_id, criterion_id, entity_id, id | — | — |
| Pièces du dossier | `public_tenders/pieces` | assignee_id, bid_id, due_on, entity_id, id, mandatory, prepared_by_id, section, status, title, type_id, vault_id | ready, approve, redo, skip | write_online |
| Lots répondus | `public_tenders/bid-lots` | bid_id, entity_id, id, lot_id | — | — |
| Bordereau des prix | `public_tenders/prices` | bid_id, code, entity_id, id, label, lot_id | — | — |
| Groupement et sous-traitants | `public_tenders/partners` | agreement_on, bid_id, contact_id, entity_id, id | — | — |
| Questions à l'acheteur | `public_tenders/questions` | answered_on, asked_on, bid_id, entity_id, id, title | — | — |
| Ouverture des plis | `public_tenders/competitors` | bid_id, entity_id, id, name | — | — |
| Recours | `public_tenders/appeals` | bid_id, entity_id, id, limit_on, sent_on, stage, status, title | send, accept, reject | — |
| Documents du coffre | `public_tenders/vault` | entity_id, expires_on, id, issued_on, kind, owner_id, title, type_id | — | — |
| Références | `public_tenders/references` | category, description, ended_on, entity_id, id, proof_id, started_on, title | — | — |
| Personnel clé | `public_tenders/staff` | consent_on, cv_id, entity_id, id, name | — | — |
| Cautions et garanties | `public_tenders/guarantees` | bid_id, contract_id, entity_id, expires_on, id, issued_on, kind, released_on, status | issue, deliver, release, call, cancel | — |
| Marchés | `public_tenders/contracts` | bid_id, buyer_id, category, end_on, entity_id, final_on, id, manager_id, notified_on, number, provisional_on, rules_id, signed_on, start_on, status, title | terminate | estimate_penalties, register_contract, create_project, invoice_retention |
| Ordres de service | `public_tenders/service-orders` | contract_id, description, effective_on, entity_id, id | — | — |
| Avenants | `public_tenders/amendments` | contract_id, entity_id, id, signed_on, title | — | — |
| Décomptes | `public_tenders/statements` | approved_on, contract_id, entity_id, id, number, paid_on, period_end, sent_on, status | send, approve, pay, reject | invoice |
| Réceptions | `public_tenders/acceptances` | contract_id, entity_id, held_on, id, lifted_on, reserves_until | — | — |
| Types de pièces | `public_tenders/piece-types` | code, description, entity_id, id, name, section | — | — |
| Critères de décision | `public_tenders/criteria` | code, description, entity_id, id, name | — | — |
| Motifs de perte | `public_tenders/loss-reasons` | code, entity_id, id, name | — | — |
| Règles des pays | `public_tenders/rules` | code, entity_id, id, name | — | — |
| Jours fériés | `public_tenders/holidays` | date, entity_id, id, name | — | — |

## Événements émis

- `public_tenders.appeal.sent`
- `public_tenders.bid.cancelled`
- `public_tenders.bid.decision_asked`
- `public_tenders.bid.go`
- `public_tenders.bid.lost`
- `public_tenders.bid.no_go`
- `public_tenders.bid.submitted`
- `public_tenders.bid.won`
- `public_tenders.contract.moved`
- `public_tenders.contract.terminated`
- `public_tenders.guarantee.called`
- `public_tenders.guarantee.released`
- `public_tenders.notice.cancelled`
- `public_tenders.statement.approved`
- `public_tenders.statement.paid`
- `public_tenders.statement.sent`
