# API REST — module library

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/library/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Notices | `library/records` | doc_type, format, isbn | — | — |
| Types d'exemplaire | `library/item-types` | is_active | — | — |
| Exemplaires | `library/items` | barcode, location, record_id, status | repair, back_on_shelf, withdraw | checkout, checkin, lost |
| Catégories de lecteurs | `library/patron-categories` | is_active | — | — |
| Lecteurs | `library/patrons` | card_number, category_id | — | — |
| Prêts | `library/loans` | item_id, patron_id | — | renew |
| Réservations | `library/holds` | patron_id, record_id, status | cancel | — |
| Amendes | `library/fines` | patron_id, reason | — | — |

## Événements émis

- `library.item.withdrawn`
