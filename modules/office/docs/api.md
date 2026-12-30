# API REST — module office

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/office/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Documents | `office/documents` | description, edited_at, edited_by_id, entity_id, folder_id, id, kind, name, owner_id | — | duplicate, trash, take_out, star, read_text, write_markdown, make_link |
| Dossiers | `office/folders` | entity_id, id, name, owner_id, parent_id | — | remove |
| Versions | `office/versions` | created_at, created_by_id, document_id, entity_id, id, label, number, reason | — | bring_back |
| Commentaires | `office/comments` | author_id, closed_by_id, created_at, document_id, entity_id, id, parent_id, status | — | close |
| Partages | `office/shares` | document_id, entity_id, folder_id, id, level, unit_id, until, user_id | — | unshare |
| Liens de partage | `office/links` | document_id, entity_id, expires_at, id, revoked_at | — | revoke |
| Modèles de documents | `office/templates` | code, description, entity_id, id, kind, name | — | — |

## Événements émis

- `office.comment.added`
- `office.document.changed`
- `office.document.shared`
- `office.documents.transferred`
