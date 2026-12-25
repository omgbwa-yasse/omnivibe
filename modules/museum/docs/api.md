# API REST — module museum

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/museum/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Emplacements | `museum/locations` | kind, parent_id | — | — |
| Dénominations | `museum/object-names` | is_active | — | — |
| Entrées | `museum/entries` | reason | — | — |
| Objets | `museum/objects` | inventory_number, location_id, object_name_id, status | accession, return_to_owner, deaccession | move |
| Mouvements | `museum/movements` | obj_id | — | — |
| Constats d'état | `museum/conditions` | condition, obj_id | — | — |
| Restaurations | `museum/treatments` | obj_id | — | — |
| Prêts | `museum/loans` | direction, status | approve, refuse, start, return | — |
| Expositions | `museum/exhibitions` | location_id | — | add_objects |

## Événements émis

- `museum.loan.returned`
- `museum.loan.started`
- `museum.object.accessioned`
- `museum.object.deaccessioned`
