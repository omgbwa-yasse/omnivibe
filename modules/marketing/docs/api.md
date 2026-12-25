# API REST — module marketing

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/marketing/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Campagnes | `marketing/campaigns` | approved_by_id, channel, code, entity_id, id, mailing_list_id, name, number, objective, owner_id, segment_id, status, template_id | submit, approve, reject, schedule, unschedule, send, cancel | preview_audience, stats, pick_winner, duplicate |
| Destinataires | `marketing/recipients` | address, campaign_id, contact_id, created_lead_id, entity_id, id, lead_id, name, state, variant | — | mark_bounced |
| Liens suivis | `marketing/links` | campaign_id, entity_id, id | — | — |
| Coûts des campagnes | `marketing/costs` | campaign_id, entity_id, id, label, on, supplier_id | — | — |
| Listes de diffusion | `marketing/lists` | code, description, entity_id, id, is_active, name | — | — |
| Abonnés | `marketing/subscriptions` | contact_id, email, entity_id, id, lead_id, mailing_list_id, name, source, status | — | suppress |
| Segments | `marketing/segments` | base, code, entity_id, id, is_active, name | — | count |
| Liste d'exclusion | `marketing/suppressions` | email, entity_id, id, phone, reason | — | — |
| Publications | `marketing/contents` | author_id, campaign_id, channel, entity_id, id, publish_on, reviewer_id, status, title | start_draft, submit, approve, reject, publish, cancel | record_results |
| Modèles de message | `marketing/templates` | channel, code, entity_id, id, is_active, name | — | preview |

## Événements émis

- `marketing.campaign.approved`
- `marketing.campaign.rejected`
- `marketing.campaign.scheduled`
- `marketing.campaign.sent`
- `marketing.campaign.submitted`
- `marketing.content.approved`
- `marketing.content.published`
- `marketing.content.submitted`
- `marketing.lead.generated`
- `marketing.recipient.unsubscribed`
