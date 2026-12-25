# API REST — module crm

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/crm/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Pistes | `crm/leads` | account_id, campaign_ref, contact_id, description, duplicate_of_id, email, entity_id, id, number, opportunity_id, owner_id, rating, source_id, status, team_id, title | mark_contacted, qualify, convert, disqualify, reopen | merge, rescore, reassign, enroll |
| Doublons à vérifier | `crm/duplicates` | entity_id, id, lead_id, other_id, status | — | merge_pair, dismiss |
| Envois des formulaires | `crm/submissions` | entity_id, form_id, id, lead_id, rejected | — | — |
| Opportunités | `crm/opportunities` | account_id, campaign_ref, contact_id, description, entity_id, expected_close, id, is_stalled, lead_id, lost_reason_id, name, number, owner_id, pipeline_id, quote_id, source_id, stage_id, status, team_id | win, lose, reopen | move_stage, make_quote, enroll |
| Produits de l'opportunité | `crm/opportunity-lines` | entity_id, id, label, opportunity_id, product_id | — | — |
| Historique des étapes | `crm/stage-changes` | entity_id, from_stage_id, id, opportunity_id, to_stage_id | — | — |
| Objectifs commerciaux | `crm/targets` | entity_id, id, month, team_id, user_id, year | — | — |
| Activités | `crm/activities` | contact_id, due_on, enrollment_id, entity_id, id, lead_id, opportunity_id, owner_id, status, type_id | done, cancel | — |
| Séquences de relance | `crm/sequences` | code, entity_id, id, is_active, name | — | — |
| Étapes des séquences | `crm/sequence-steps` | activity_type_id, entity_id, id, sequence_id | — | — |
| Inscriptions aux séquences | `crm/enrollments` | entity_id, id, lead_id, opportunity_id, sequence_id, status | stop | — |
| Équipes commerciales | `crm/teams` | code, entity_id, id, is_active, leader_id, name, territory_id | — | — |
| Membres des équipes | `crm/team-members` | entity_id, id, is_active, team_id, user_id | — | — |
| Territoires | `crm/territories` | code, entity_id, id, is_active, name | — | — |
| Domaines des comptes | `crm/account-domains` | account_id, domain, entity_id, id | — | — |
| Pipelines | `crm/pipelines` | code, entity_id, id, is_active, name, team_id | — | — |
| Étapes | `crm/stages` | code, entity_id, id, is_active, kind, name, pipeline_id | — | — |
| Origines des pistes | `crm/sources` | code, entity_id, id, is_active, name | — | — |
| Motifs de perte | `crm/lost-reasons` | code, entity_id, id, is_active, name | — | — |
| Types d'activité | `crm/activity-types` | code, entity_id, id, is_active, name | — | — |
| Règles de notation | `crm/scoring-rules` | code, entity_id, field, id, is_active, name | — | — |
| Formulaires de capture | `crm/forms` | code, entity_id, id, is_active, name, source_id, team_id | — | embed_code |

## Événements émis

- `crm.activity.done`
- `crm.activity.overdue`
- `crm.lead.assigned`
- `crm.lead.converted`
- `crm.lead.created`
- `crm.lead.disqualified`
- `crm.lead.merged`
- `crm.lead.qualified`
- `crm.opportunity.created`
- `crm.opportunity.lost`
- `crm.opportunity.quoted`
- `crm.opportunity.reopened`
- `crm.opportunity.stage_changed`
- `crm.opportunity.stalled`
- `crm.opportunity.won`
- `crm.sequence.finished`
