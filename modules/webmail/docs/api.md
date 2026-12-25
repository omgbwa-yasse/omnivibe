# API REST — module webmail

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/webmail/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| E-mails | `webmail/messages` | account_id, entity_id, folder_id, from_address, has_attachments, id, incoming, is_flagged, is_read, status, thread_id | — | send, reply, forward, mark_read, mark_unread, flag, move, tag |
| Conversations | `webmail/threads` | account_id, entity_id, id | — | — |
| Pièces jointes | `webmail/attachments` | entity_id, id, message_id | — | — |
| Étiquettes posées | `webmail/message-tags` | entity_id, id, message_id, tag_id | — | — |
| Doublons | `webmail/duplicates` | account_id, entity_id, existing_id, folder_id, id, resolved_by_id, status | — | import_anyway, ignore |
| Comptes de messagerie | `webmail/accounts` | entity_id, id, name, number, owner_id, shared, status | pause, resume | set_password, test_connection, sync_now |
| Délégués | `webmail/delegates` | account_id, entity_id, id, user_id | — | — |
| Dossiers | `webmail/folders` | account_id, entity_id, id, kind, name | — | — |
| Synchronisations | `webmail/sync-runs` | account_id, entity_id, id, ok | — | — |
| Règles de tri | `webmail/rules` | account_id, add_tag_id, entity_id, id, is_active, move_to_id, name | — | — |
| Étiquettes | `webmail/tags` | code, entity_id, id, name | — | — |

## Événements émis

- `webmail.account.failed`
- `webmail.account.paused`
- `webmail.account.resumed`
- `webmail.duplicate.found`
- `webmail.message.failed`
- `webmail.message.received`
- `webmail.message.sent`
