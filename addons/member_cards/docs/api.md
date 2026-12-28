# API REST — module member_cards

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/member_cards/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Modèles de cartes | `member_cards/templates` | code, entity_id, id, name, source | — | issue_batch |
| Cartes émises | `member_cards/cards` | entity_id, id, issued_on, number, record_ref, source, status, template_id, title, valid_until | revoke | render, renew |

## Événements émis

- `member_cards.card.revoked`
