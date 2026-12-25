# API REST — module chat

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/chat/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Canaux | `chat/channels` | description, entity_id, id, kind, name, status, unit_id | archive_channel, reactivate | join, leave, mute, mark_read, export |
| Messages | `chat/messages` | author_id, channel_id, entity_id, id, is_pinned, parent_id | — | delete_message, hide, unhide, pin, react, save_message |
| Membres des canaux | `chat/members` | channel_id, entity_id, id, role, user_id | — | — |
| Fichiers | `chat/files` | entity_id, id, message_id | — | — |
| Réactions | `chat/reactions` | entity_id, id, message_id, user_id | — | — |
| Messages enregistrés | `chat/saved` | entity_id, id, message_id, user_id | — | — |
| Statuts | `chat/presence` | entity_id, id, state, user_id | — | — |
| Journal de modération | `chat/moderation` | action, channel_id, created_by_id, entity_id, id, message_id | — | — |

## Événements émis

- `chat.channel.archived`
- `chat.channel.created`
- `chat.channel.reactivated`
- `chat.message.posted`
