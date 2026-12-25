# API REST — module communication

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/communication/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Conversations | `communication/conversations` | assignee_id, channel_id, contact_id, entity_id, id, is_overdue, lead_id, number, opportunity_id, priority, status | resolve, reopen, close | reply, note, assign, mark_read, to_lead |
| Messages | `communication/messages` | author_id, conversation_id, delivery, direction, entity_id, id | — | — |
| Canaux | `communication/channels` | code, default_assignee_id, entity_id, id, is_active, kind, name | — | — |
| Agents des canaux | `communication/channel-agents` | channel_id, entity_id, id, user_id | — | — |
| Réponses types | `communication/canned-responses` | code, entity_id, id, is_active, name, shortcut | — | — |
| Communiqués de presse | `communication/press-releases` | approved_by_id, author_id, entity_id, id, number, press_list, spokesperson_id, status, title | submit, approve, reject, publish, cancel | — |
| Journalistes et médias | `communication/media-contacts` | contact_id, entity_id, id, is_active, media_type | — | — |
| Envois aux médias | `communication/press-distributions` | entity_id, id, media_contact_id, release_id | — | — |
| Retombées presse | `communication/coverage` | entity_id, id, published_on, release_id, title, tone | — | — |
| Annonces internes | `communication/announcements` | author_id, entity_id, id, pinned, status, title | publish, withdraw, file | acknowledge, ack_stats |
| Charte et banque de visuels | `communication/brand-assets` | code, entity_id, id, is_active, kind, name | — | — |
| Plans de communication | `communication/plans` | entity_id, id, name, owner_id, status, year | activate, close | progress |
| Actions du plan | `communication/plan-actions` | entity_id, id, owner_id, plan_id, state, title | — | — |

## Événements émis

- `communication.announcement.published`
- `communication.conversation.assigned`
- `communication.conversation.created`
- `communication.conversation.overdue`
- `communication.conversation.resolved`
- `communication.message.received`
- `communication.message.sent`
- `communication.press.approved`
- `communication.press.published`
