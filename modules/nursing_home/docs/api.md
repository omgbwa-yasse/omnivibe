# API REST — module nursing_home

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/nursing_home/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Chambres | `nursing_home/rooms` | code, entity_id | — | — |
| Résidents | `nursing_home/residents` | contact_id, dependency, entity_id, payer_id, room_id, status | hospitalise, come_back, leave | bill_month |
| Plan de soins | `nursing_home/care-plan` | entity_id, is_active, resident_id, review_on | — | — |
| Traitements | `nursing_home/medications` | end_on, entity_id, resident_id | — | — |
| Prises de médicaments | `nursing_home/administrations` | created_by_id, entity_id, order_id, outcome | — | — |
| Factures mensuelles | `nursing_home/bills` | entity_id, invoice_id, month, resident_id | — | — |

## Événements émis

- `nursing_home.resident.left`
