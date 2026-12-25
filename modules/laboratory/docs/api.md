# API REST — module laboratory

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/laboratory/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Catalogue des analyses | `laboratory/tests` | code, entity_id, name, section, specimen | — | — |
| Demandes d'analyses | `laboratory/requests` | entity_id, invoice_id, number, patient_id, priority, requested_on, status, validated_by_id | collect, analysed, validate, deliver, reopen, cancel | report |
| Résultats | `laboratory/results` | entity_id, flag, request_id, test_id | — | — |

## Événements émis

- `laboratory.request.collected`
- `laboratory.request.delivered`
- `laboratory.request.validated`
