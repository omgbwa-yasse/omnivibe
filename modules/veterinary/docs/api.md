# API REST — module veterinary

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/veterinary/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Animaux | `veterinary/animals` | entity_id, microchip, name, owner_id, species | — | history |
| Consultations | `veterinary/visits` | animal_id, date, entity_id, invoice_id, number, status | close, cancel | — |
| Soins et médicaments | `veterinary/visit-lines` | description, entity_id, product_id, visit_id | — | — |
| Vaccinations | `veterinary/vaccinations` | animal_id, entity_id, next_due, vaccine | — | — |

## Événements émis

- `veterinary.visit.closed`
