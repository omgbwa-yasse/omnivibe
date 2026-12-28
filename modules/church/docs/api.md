# API REST — module church

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/church/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Types de groupes | `church/group-kinds` | code, entity_id, id, name | — | — |
| Sacrements et actes | `church/sacrament-types` | code, entity_id, id, name | — | — |
| Types de cultes | `church/service-types` | code, entity_id, id, name | — | — |
| Fonds et affectations | `church/funds` | code, entity_id, id, name | — | post_to_accounting |
| Membres | `church/members` | birth_date, contact_id, entity_id, first_visit, household_id, id, joined_on, number, sex, status | attend, admit, deactivate, reactivate, transfer, decease | attestation, giving_statement, start_path, transfer_to_church |
| Foyers | `church/households` | entity_id, id, name | — | — |
| Groupes et ministères | `church/groups` | code, entity_id, id, kind_id, leader_id, name | — | — |
| Membres des groupes | `church/group-members` | entity_id, group_id, id, joined_on, left_on, member_id | — | — |
| Registres | `church/registers` | date, entity_id, id, member_id, number, spouse_id, type_id | — | certificate |
| Cultes et réunions | `church/services` | date, entity_id, id, type_id | — | roll_call |
| Présences | `church/attendance` | entity_id, id, member_id, service_id | — | — |
| Dîmes et offrandes | `church/gifts` | date, entity_id, fund_id, id, member_id, method, number, pledge_id, service_id, status | cancel | — |
| Engagements | `church/pledges` | end, entity_id, fund_id, id, member_id, start | — | progress |
| Visites pastorales | `church/visits` | date, entity_id, follow_up, id, member_id, visitor_id | — | — |
| Sujets de prière | `church/prayers` | date, entity_id, id, member_id, status | answer, close | — |
| Intercesseurs | `church/intercessions` | entity_id, id, intercessor_id, prayer_id, since | — | — |
| Parcours d'intégration | `church/paths` | code, entity_id, id, name | — | — |
| Étapes des parcours | `church/path-steps` | entity_id, id, name, path_id | — | — |
| Intégration des nouveaux | `church/enrollments` | entity_id, id, member_id, mentor_id, path_id, started_on, status | drop | — |
| Avancement des étapes | `church/step-progress` | done_on, due_on, enrollment_id, entity_id, id, step_id | — | complete |
| Suivi des contacts | `church/follow-ups` | by_id, date, entity_id, id, member_id, next_on | — | — |
| Rapports de cellules | `church/cell-reports` | date, entity_id, group_id, id | — | — |
| Cercle à évangéliser (oikos) | `church/oikos` | entity_id, id, member_id, name | — | — |
| Déroulé du culte | `church/service-items` | entity_id, id, service_id, title | — | — |
| Prédications | `church/sermons` | date, entity_id, id, series, service_id, title | — | — |
| Rendez-vous pastoraux | `church/appointments` | entity_id, id, member_id, pastor_id, starts_at, status | hold, cancel, no_show | — |
| Notes d'accompagnement | `church/counseling` | appointment_id, date, entity_id, id, member_id | — | — |
| Campagnes de collecte | `church/campaigns` | code, end, entity_id, fund_id, id, name, start, status | close | progress |
| Transferts entre églises | `church/church-transfers` | date, entity_id, id, member_id | — | — |
| Témoignages | `church/testimonies` | date, entity_id, id, member_id, status, title | publish, reject | — |

## Événements émis

- `church.campaign.closed`
- `church.gift.cancelled`
- `church.member.admitted`
- `church.member.deceased`
- `church.member.transferred`
- `church.testimony.published`
