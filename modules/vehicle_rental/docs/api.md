# API REST — module vehicle_rental

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/vehicle_rental/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Réservations | `vehicle_rental/reservations` | branch_in_id, branch_out_id, category_id, customer_id, driver_id, entity_id, number, start, status, vehicle_id | confirm, convert, cancel, no_show | — |
| Contrats de location | `vehicle_rental/agreements` | branch_in_id, branch_out_id, contract_id, customer_id, driver_id, entity_id, invoice_id, number, status, vehicle_id | open, return, cancel | extend |
| États des lieux | `vehicle_rental/inspections` | agreement_id, entity_id, kind | — | sign |
| Options vendues | `vehicle_rental/options` | agreement_id, entity_id, extra_id | — | — |
| Conducteurs additionnels | `vehicle_rental/additional-drivers` | agreement_id, driver_id, entity_id | — | — |
| Prolongations | `vehicle_rental/extensions` | agreement_id, entity_id | — | — |
| Conducteurs | `vehicle_rental/drivers` | blacklisted, contact_id, entity_id, full_name, licence_number | — | refuse, reinstate |
| Flotte | `vehicle_rental/vehicles` | branch_id, category_id, entity_id, plate, status | maintenance, release, retire | — |
| Documents des véhicules | `vehicle_rental/documents` | entity_id, kind, valid_until, vehicle_id | — | — |
| Transferts entre agences | `vehicle_rental/transfers` | convoy_driver_id, destination_id, entity_id, origin_id, status, vehicle_id | depart, arrive, cancel | — |
| Immobilisations | `vehicle_rental/downtimes` | entity_id, kind, status, vehicle_id | — | close |
| Cautions | `vehicle_rental/deposits` | agreement_id, entity_id, release_due, status | — | release, retain |
| Dommages | `vehicle_rental/damages` | agreement_id, damage_type_id, description, entity_id, invoice_id, status, vehicle_id | — | charge, waive, repair |
| Contraventions | `vehicle_rental/fines` | agreement_id, entity_id, invoice_id, reference, status, vehicle_id | recharge, designate, company, contest | — |
| Sinistres | `vehicle_rental/incidents` | agreement_id, description, entity_id, kind, status, vehicle_id | to_insurer, close | — |
| Catégories et tarifs | `vehicle_rental/categories` | code, entity_id, is_active, name | — | — |
| Agences | `vehicle_rental/branches` | code, entity_id, is_active, name | — | — |
| Allers simples autorisés | `vehicle_rental/routes` | destination_id, entity_id, origin_id | — | — |
| Saisons | `vehicle_rental/seasons` | code, entity_id, is_active, name | — | — |
| Dégressivité par durée | `vehicle_rental/duration-bands` | code, entity_id, is_active, name | — | — |
| Options et assurances | `vehicle_rental/extras` | code, entity_id, is_active, kind, name | — | — |
| Barème des dommages | `vehicle_rental/damage-types` | code, entity_id, is_active, name | — | — |

## Événements émis

- `vehicle_rental.agreement.opened`
- `vehicle_rental.agreement.overdue`
- `vehicle_rental.agreement.returned`
- `vehicle_rental.damage.charged`
- `vehicle_rental.deposit.released`
- `vehicle_rental.fine.recharged`
- `vehicle_rental.incident.declared`
- `vehicle_rental.reservation.confirmed`
- `vehicle_rental.service.due`
- `vehicle_rental.transfer.arrived`
- `vehicle_rental.vehicle.available`
- `vehicle_rental.vehicle.maintenance`
- `vehicle_rental.vehicle.unavailable`
