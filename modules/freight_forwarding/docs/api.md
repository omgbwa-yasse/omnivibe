# API REST — module freight_forwarding

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/freight_forwarding/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Dossiers de transit | `freight_forwarding/shipments` | carrier_ref_id, customer_id, direction, entity_id, eta, invoice_id, mode, number, port_of_discharge_id, port_of_loading_id, regime_id, status, terminal_id, transport_document | documents, declare, release, deliver, close, cancel | track, tracking, margin, balance |
| Cotations | `freight_forwarding/quotations` | customer_id, entity_id, number, shipment_id, status | send, accept, refuse | — |
| Lignes de cotation | `freight_forwarding/quotation-lines` | entity_id, label, quotation_id | — | — |
| Documents du dossier | `freight_forwarding/documents` | doc_type_id, entity_id, shipment_id, state | — | — |
| Colisage | `freight_forwarding/packages` | entity_id, shipment_id | — | — |
| Conteneurs | `freight_forwarding/containers` | entity_id, number, returned_on, shipment_id | — | — |
| Transports de livraison | `freight_forwarding/haulages` | container_id, entity_id, haulier_id, planned_on, shipment_id, status | depart, deliver, cancel | — |
| Suivi | `freight_forwarding/events` | code, entity_id, shipment_id | — | — |
| Litiges marchandises | `freight_forwarding/claims` | against, description, entity_id, shipment_id, status | file, settle, reject | — |
| Déclarations en douane | `freight_forwarding/declarations` | entity_id, shipment_id, status | lodge, assess, pay | — |
| Articles (codes SH) | `freight_forwarding/declaration-lines` | declaration_id, description, entity_id, hs_code, hs_id | — | — |
| Débours et prestations | `freight_forwarding/charges` | entity_id, estimated, kind, label, shipment_id, supplier_id | — | — |
| Provisions du client | `freight_forwarding/advances` | entity_id, method, shipment_id | — | — |
| Sous-traitance | `freight_forwarding/subcontracts` | entity_id, shipment_id, status, supplier_id | done, cancel | — |
| Incoterms 2020 | `freight_forwarding/incoterms` | code, entity_id, name | — | — |
| Types de documents | `freight_forwarding/document-types` | code, entity_id, name | — | — |
| Régimes douaniers | `freight_forwarding/regimes` | code, direction, entity_id, name | — | — |
| Ports et lieux | `freight_forwarding/places` | code, country, entity_id, kind, name | — | — |
| Compagnies et transporteurs | `freight_forwarding/carriers` | code, entity_id, mode, name | — | — |
| Franchises et surestaries | `freight_forwarding/free-time` | carrier_id, entity_id, kind | — | — |
| Terminaux et magasinage | `freight_forwarding/terminals` | code, entity_id, name, place_id | — | — |
| Tarif (codes SH) | `freight_forwarding/hs-codes` | code, description, entity_id | — | — |

## Événements émis

- `freight_forwarding.claim.filed`
- `freight_forwarding.container.free_time_ending`
- `freight_forwarding.duties.paid`
- `freight_forwarding.haulage.delivered`
- `freight_forwarding.quotation.accepted`
- `freight_forwarding.quotation.sent`
- `freight_forwarding.shipment.closed`
- `freight_forwarding.shipment.declared`
- `freight_forwarding.shipment.delivered`
- `freight_forwarding.shipment.released`
