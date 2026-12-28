# API REST — module bookstore

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/bookstore/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Genres | `bookstore/genres` | code, entity_id, id, name | — | — |
| Classes | `bookstore/levels` | code, entity_id, id, name | — | — |
| Livres | `bookstore/books` | entity_id, genre_id, id, isbn, level_id, publisher_id, title | — | — |
| Auteurs des livres | `bookstore/book-authors` | author_id, book_id, entity_id, id | — | — |
| Auteurs | `bookstore/authors` | entity_id, id, name | — | — |
| Éditeurs | `bookstore/publishers` | entity_id, id, name, supplier_id | — | — |
| Listes scolaires | `bookstore/school-lists` | entity_id, id, level_id, school_id, school_year, status | publish, archive, revise | total, sell |
| Articles des listes | `bookstore/school-list-items` | entity_id, id, list_id, packaging_id, product_id | — | — |

## Événements émis

- `bookstore.list.published`
