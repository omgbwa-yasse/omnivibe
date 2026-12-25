# API REST — module dental

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/dental/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Patients | `dental/patients` | contact_id, entity_id, next_recall | — | chart |
| Schéma dentaire | `dental/teeth` | entity_id, patient_id, state, tooth | — | — |
| Plans de traitement (devis) | `dental/plans` | date, entity_id, invoice_id, number, patient_id, status | accept, finish, cancel | — |
| Soins | `dental/items` | entity_id, plan_id, tooth | — | — |

## Événements émis

- `dental.plan.accepted`
- `dental.plan.done`
