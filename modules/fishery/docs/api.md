# API REST — module fishery

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/fishery/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Espèces | `fishery/species` | is_active | — | — |
| Bassins et cages | `fishery/units` | kind | — | — |
| Lots en élevage | `fishery/stockings` | status, unit_id | close | sample, feed, harvest, report |
| Nourrissage | `fishery/feeds` | stocking_id | — | — |
| Pêches de contrôle | `fishery/samplings` | stocking_id | — | — |
| Qualité de l'eau | `fishery/water` | unit_id | — | — |
| Navires | `fishery/vessels` | kind | — | — |
| Licences | `fishery/licences` | vessel_id | — | — |
| Repos biologique | `fishery/closed-seasons` | species_id | — | — |
| Quotas | `fishery/quotas` | species_id, year | — | — |
| Marées | `fishery/trips` | status, vessel_id | land | — |
| Journal de pêche | `fishery/catches` | species_id, trip_id | — | sell |
| Premières ventes | `fishery/first-sales` | catch_id | — | — |

## Événements émis

- `fishery.stocking.harvested`
- `fishery.trip.landed`
- `fishery.unit.density_alert`
- `fishery.water.alert`
