# API REST — module garage

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/garage/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Ordres de réparation | `garage/orders` | advisor_id, bay_id, date_in, entity_id, invoice_id, number, source, status, vehicle_id | quote, approve, start, wait_parts, resume, finish, deliver, cancel | checkin, requote, quality_check |
| Rendez-vous atelier | `garage/bookings` | bay_id, entity_id, order_id, start, status, vehicle_id | arrive, no_show, cancel | — |
| Opérations | `garage/jobs` | bay_id, description, entity_id, operation_id, order_id, rate_id, status, technician_id | — | clock_in, clock_out, finish, cancel, add_parts |
| Lignes (main-d'œuvre, pièces) | `garage/lines` | description, entity_id, job_id, kind, order_id, product_id, technician_id | — | — |
| Devis | `garage/quotes` | entity_id, order_id, status | — | accept, refuse |
| Réceptions (état des lieux) | `garage/checkins` | entity_id, order_id | — | — |
| Pointages | `garage/times` | entity_id, job_id, technician_id | — | — |
| Pièces à commander | `garage/part-requests` | entity_id, order_id, product_id, status, supplier_id | — | order_part, receive |
| Sous-traitance | `garage/sublets` | description, entity_id, line_id, order_id, status, supplier_id | — | send, return |
| Contrôles qualité | `garage/quality-checks` | checked_by_id, entity_id, order_id, result | — | — |
| Prêts de véhicules de courtoisie | `garage/courtesy-loans` | entity_id, order_id, status, vehicle_id | — | return |
| Véhicules clients | `garage/vehicles` | customer_id, entity_id, make, plate, service_plan_id, vin | — | history |
| Garanties | `garage/warranties` | description, entity_id, line_id, order_id, vehicle_id | — | — |
| Retours sous garantie | `garage/claims` | description, entity_id, order_id, status, warranty_id | accept, refuse | — |
| Rappels d'entretien | `garage/reminders` | entity_id, status, vehicle_id | — | send |
| Campagnes de rappel | `garage/recalls` | code, entity_id, is_active, make, name, operation_id | — | scan |
| Véhicules concernés par un rappel | `garage/recall-matches` | campaign_id, entity_id, order_id, status, vehicle_id | — | — |
| Ponts et postes | `garage/bays` | code, entity_id, is_active, name | — | — |
| Taux horaires | `garage/rates` | code, entity_id, is_active, name | — | — |
| Barème des opérations | `garage/operations` | code, entity_id, is_active, name, rate_id | — | price |
| Plans d'entretien | `garage/service-plans` | code, entity_id, is_active, name | — | — |
| Opérations des plans | `garage/service-plan-items` | entity_id, operation_id, plan_id | — | — |
| Points de contrôle | `garage/inspection-points` | code, entity_id, is_active, name, stage | — | — |
| Véhicules de courtoisie | `garage/courtesy-vehicles` | code, entity_id, is_active, name, plate | — | — |

## Événements émis

- `garage.order.approved`
- `garage.order.cancelled`
- `garage.order.delivered`
- `garage.order.done`
- `garage.order.quoted`
- `garage.order.started`
- `garage.quote.revised`
- `garage.service.due`
- `garage.warranty.accepted`
