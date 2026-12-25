# API REST — module real_estate_agency

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/real_estate_agency/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Mandats | `real_estate_agency/mandates` | agent_id, end_date, kind, owner_id, status | activate, cancel | — |
| Biens proposés | `real_estate_agency/listings` | city, mandate_id, price, property_type, published, rooms | — | publish |
| Prospects | `real_estate_agency/leads` | city, contact_id, kind, status | win, lose | matches |
| Visites | `real_estate_agency/visits` | agent_id, listing_id, scheduled_at, status | done, no_show, cancel | — |
| Offres | `real_estate_agency/offers` | buyer_id, listing_id, status | accept, refuse, withdraw | — |
| Ventes conclues | `real_estate_agency/deals` | number, status | close, cancel | — |
| Commissions des agents | `real_estate_agency/agent-commissions` | agent_id, deal_id, paid | — | — |

## Événements émis

- `real_estate_agency.deal.cancelled`
- `real_estate_agency.deal.closed`
- `real_estate_agency.mandate.activated`
- `real_estate_agency.mandate.cancelled`
- `real_estate_agency.mandate.expired`
- `real_estate_agency.offer.accepted`
- `real_estate_agency.visit.done`
