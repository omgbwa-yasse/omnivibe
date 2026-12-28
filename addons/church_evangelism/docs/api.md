# API REST — module church_evangelism

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/church_evangelism/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Campagnes | `church_evangelism/campaigns` | code, end, entity_id, id, name, start, status | launch, close | report |
| Zones | `church_evangelism/zones` | campaign_id, entity_id, id, name | — | — |
| Équipes | `church_evangelism/teams` | campaign_id, entity_id, id, leader_id, name | — | — |
| Équipiers | `church_evangelism/team-members` | entity_id, id, member_id, team_id | — | — |
| Sorties | `church_evangelism/outings` | date, entity_id, id, status, team_id, zone_id | done, cancel | — |
| Personnes rencontrées | `church_evangelism/contacts` | entity_id, id, interest, name, outing_id, status | followed, lost | to_visitor |

## Événements émis

- `church_evangelism.campaign.closed`
