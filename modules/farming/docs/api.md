# API REST — module farming

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/farming/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Parcelles | `farming/plots` | organic, tenure | — | — |
| Cultures | `farming/crops` | family | — | — |
| Campagnes | `farming/seasons` |  | — | — |
| Cycles culturaux | `farming/cycles` | crop_id, plot_id, season_id, status | sow, close_harvest, fail | harvest, margin |
| Types d'intervention | `farming/operation-types` | kind | — | — |
| Interventions | `farming/operations` | cycle_id, type_id | — | add_input |
| Intrants | `farming/inputs` | operation_id, product_id | — | — |
| Lots de récolte | `farming/lots` | cycle_id, number | — | sell, trace |
| Ventes de lots | `farming/lot-sales` | buyer_id, lot_id | — | — |

## Événements émis

- `farming.cycle.harvested`
- `farming.cycle.sown`
