# API REST — module associations

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/associations/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Types d'associations | `associations/types` | code, entity_id, id, name | — | — |
| Catégories de membres | `associations/categories` | code, entity_id, id, name | — | — |
| Postes et fonctions | `associations/offices` | code, entity_id, id, name | — | — |
| Barème de solidarité | `associations/aid-kinds` | code, entity_id, id, name | — | — |
| Associations | `associations/associations` | code, contact_id, declared_on, entity_id, founded_on, id, legal_form, name, status, type_id | activate, suspend, dissolve | financial_report, membership_report, candidate_lists |
| Statuts et règlements | `associations/statutes` | adopted_on, association_id, entity_id, id, meeting_id, status | adopt | — |
| Sections et antennes | `associations/sections` | association_id, code, entity_id, id, level, name, parent_id | — | compute_remittance |
| Organes | `associations/organs` | association_id, entity_id, id, name, section_id | — | — |
| Bureau et mandats | `associations/mandates` | election_id, end, ended_on, entity_id, id, member_id, office_id, organ_id, start | — | — |
| Réunions et AG | `associations/meetings` | association_id, convened_on, entity_id, id, organ_id, starts_at, status, title | convene, open, close, cancel | attendance_sheet |
| Présences et procurations | `associations/attendance` | entity_id, id, meeting_id, member_id, proxy_id | — | — |
| Résolutions | `associations/resolutions` | entity_id, id, meeting_id, title | — | — |
| Élections internes | `associations/elections` | association_id, date, entity_id, id, meeting_id, organ_id, status, title | start_vote, proclaim, cancel | — |
| Candidatures | `associations/candidacies` | election_id, entity_id, id, member_id, office_id | — | — |
| Formalités légales | `associations/filings` | association_id, due_on, entity_id, filed_on, id, status | file, accept | — |
| Adhérents | `associations/members` | admitted_on, applied_on, area, association_id, card_valid_until, category_id, contact_id, entity_id, id, number, origin_village, section_id, sponsor_id, status | admit, reject, suspend, reinstate, resign, exclude, decease | card, renew_card, transfer, arrears |
| Transferts de section | `associations/transfers` | date, entity_id, from_section_id, id, member_id, to_section_id | — | — |
| Barèmes de cotisation | `associations/scales` | association_id, category_id, entity_id, id, section_id, valid_from | — | — |
| Appels de cotisation | `associations/calls` | association_id, due_date, entity_id, id, label, period_start, section_id, status | issue, close | — |
| Cotisations dues | `associations/dues` | call_id, due_date, entity_id, id, member_id, status | — | waive |
| Encaissements | `associations/payments` | association_id, date, entity_id, id, kind, line_id, member_id, method, number, section_id, status | cancel | — |
| Livre de caisse | `associations/cash` | activity_id, association_id, date, entity_id, id, kind, label, section_id | — | — |
| Quotes-parts | `associations/remittances` | entity_id, id, paid_on, parent_id, period_end, period_start, section_id, status | pay | — |
| Tontines rattachées | `associations/tontines` | association_id, entity_id, id, label, section_id | — | — |
| Activités et projets | `associations/activities` | association_id, description, end, entity_id, id, section_id, start, status, title | start, finish, cancel | — |
| Solidarité | `associations/aids` | description, entity_id, event_date, id, kind_id, member_id, number, paid_on, status | approve, reject, pay | — |
| Investitures (partis) | `associations/investitures` | association_id, ballot, entity_id, id, member_id, status, year | invest, reject, withdraw | — |
| Élus | `associations/elected` | end, entity_id, id, investiture_id, member_id, start | — | — |

## Événements émis

- `associations.aid.approved`
- `associations.aid.paid`
- `associations.association.activated`
- `associations.association.dissolved`
- `associations.candidate.invested`
- `associations.dues.issued`
- `associations.election.proclaimed`
- `associations.meeting.closed`
- `associations.meeting.convened`
- `associations.member.admitted`
- `associations.member.deceased`
- `associations.member.left`
- `associations.member.suspended`
- `associations.payment.cancelled`
- `associations.remittance.paid`
- `associations.statute.adopted`
