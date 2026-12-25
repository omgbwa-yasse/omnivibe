# API REST — module workplaces

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/workplaces/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Espaces de travail | `workplaces/workplaces` | category_id, description, entity_id, id, name, number, owner_id, status, template_id, visibility | suspend, reactivate, archive, close | transfer_ownership |
| Fil d'activité | `workplaces/activity` | description, entity_id, id, kind, user_id, workplace_id | — | — |
| Membres | `workplaces/members` | entity_id, id, is_active, role, user_id, workplace_id | — | — |
| Groupes | `workplaces/groups` | description, entity_id, id, name, workplace_id | — | — |
| Membres des groupes | `workplaces/group-members` | entity_id, group_id, id, member_id | — | — |
| Invitations | `workplaces/invitations` | entity_id, id, status, user_id, workplace_id | accept, decline, cancel | — |
| Demandes d'adhésion | `workplaces/requests` | entity_id, id, status, user_id, workplace_id | approve, refuse | — |
| Dossiers | `workplaces/folders` | entity_id, id, name, parent_id, workplace_id | — | — |
| Documents | `workplaces/documents` | description, entity_id, folder_id, id, is_current, locked_by_id, name, previous_id, workplace_id | — | checkout, checkin, trash, restore_document, share |
| Droits d'accès | `workplaces/access-rights` | document_id, entity_id, folder_id, group_id, id, member_id, workplace_id | — | — |
| Liens de partage | `workplaces/share-links` | document_id, entity_id, id, label, workplace_id | — | revoke |
| Favoris | `workplaces/bookmarks` | document_id, entity_id, folder_id, id, user_id, workplace_id | — | — |
| Recherches enregistrées | `workplaces/saved-searches` | entity_id, id, name, user_id, workplace_id | — | — |
| Conversations | `workplaces/conversations` | description, entity_id, id, kind, name, workplace_id | — | — |
| Participants | `workplaces/participants` | conversation_id, entity_id, id, user_id | — | — |
| Messages | `workplaces/messages` | author_id, conversation_id, entity_id, id | — | — |
| Forum | `workplaces/topics` | author_id, entity_id, id, is_pinned, title, workplace_id | — | — |
| Réponses du forum | `workplaces/topic-posts` | author_id, entity_id, id, topic_id | — | — |
| Actualités | `workplaces/posts` | author_id, entity_id, id, status, title, workplace_id | publish, unpublish | — |
| Catégories d'espaces | `workplaces/categories` | code, entity_id, id, name | — | — |
| Modèles d'espaces | `workplaces/templates` | category_id, code, description, entity_id, id, name | — | — |

## Événements émis

- `workplaces.document.added`
- `workplaces.invitation.accepted`
- `workplaces.invitation.declined`
- `workplaces.member.joined`
- `workplaces.message.posted`
- `workplaces.post.published`
- `workplaces.request.approved`
- `workplaces.request.refused`
- `workplaces.workplace.archived`
- `workplaces.workplace.closed`
- `workplaces.workplace.reactivated`
- `workplaces.workplace.suspended`
