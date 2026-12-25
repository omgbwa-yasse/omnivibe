# API REST — module mining

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/mining/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Titres | `mining/titles` | kind | — | — |
| Sites | `mining/sites` | title_id | — | dashboard |
| Produits | `mining/materials` | is_active | — | — |
| Explosifs | `mining/explosives` | is_active | — | — |
| Registre des explosifs | `mining/magazine` | blast_id, explosive_id, kind | — | — |
| Tirs | `mining/blasts` | site_id, status | fire, reconcile | balance |
| Production | `mining/production` | material_id, site_id | — | — |
| Pesées | `mining/tickets` | customer_id, material_id, site_id | — | invoice |
| Suivi environnemental | `mining/environment` | parameter, site_id | — | — |

## Événements émis

- `mining.blast.fired`
- `mining.blast.reconciled`
- `mining.environment.exceedance`
