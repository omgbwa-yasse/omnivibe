# API REST — module livestock

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/livestock/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Espèces | `livestock/species` | managed_as | — | — |
| Animaux | `livestock/animals` | pen, sex, species_id, status, tag | die | sell, gain |
| Bandes | `livestock/batches` | species_id, status | — | feed, mortality, sell, performance |
| Pesées | `livestock/weighings` | animal_id, batch_id | — | — |
| Registre sanitaire | `livestock/treatments` | animal_id, batch_id, kind | — | — |
| Reproduction | `livestock/breedings` | female_id, status | confirm, empty, lose | birth |
| Alimentation | `livestock/feedings` | batch_id | — | — |
| Mortalités | `livestock/mortalities` | batch_id | — | — |
| Ventes | `livestock/sales` | animal_id, batch_id | — | — |

## Événements émis

- `livestock.animal.dead`
- `livestock.batch.mortality_alert`
