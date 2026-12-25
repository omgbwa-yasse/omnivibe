# API REST — module passenger_transport

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/passenger_transport/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Billets | `passenger_transport/tickets` | destination_id, entity_id, number, origin_id, passenger_type_id, sold_at_station_id, status, trip_id | board, cancel | — |
| Places réservées | `passenger_transport/holds` | destination_id, entity_id, origin_id, status, ticket_id, trip_id | — | sell, release |
| Bagages | `passenger_transport/baggage` | entity_id, tag, ticket_id | — | pay |
| Versements d'agence | `passenger_transport/remittances` | agent_id, day, entity_id, station_id, status | validate, dispute | — |
| Réclamations | `passenger_transport/complaints` | description, entity_id, kind, parcel_id, status, ticket_id | answer, close | — |
| Départs | `passenger_transport/trips` | bus_id, departure, driver_id, entity_id, line_id, status, timetable_id | board, depart, arrive, cancel | sell, hold, scan, manifest, result |
| Équipages des départs | `passenger_transport/crew` | entity_id, member_id, trip_id | — | — |
| Incidents de route | `passenger_transport/incidents` | description, entity_id, kind, trip_id | — | — |
| Frais de voyage | `passenger_transport/expenses` | description, entity_id, kind, trip_id | — | — |
| Colis | `passenger_transport/parcels` | description, destination_id, entity_id, invoice_id, number, origin_id, sender_id, status, trip_id | deliver, return | invoice |
| Suivi des colis | `passenger_transport/parcel-events` | entity_id, parcel_id, station_id, status | — | — |
| Gares et agences | `passenger_transport/stations` | city, code, entity_id, name | — | — |
| Lignes | `passenger_transport/lines` | code, entity_id, is_active, name | — | — |
| Arrêts | `passenger_transport/stops` | entity_id, line_id, station_id | — | — |
| Tarifs | `passenger_transport/fares` | destination_id, entity_id, line_id, origin_id | — | — |
| Horaires-types | `passenger_transport/timetables` | bus_id, entity_id, is_active, line_id | — | generate |
| Types de voyageurs | `passenger_transport/passenger-types` | code, entity_id, is_active, name | — | — |
| Bus | `passenger_transport/buses` | comfort, entity_id, layout_id, plate, status, travel_class_id | maintenance, back_in_service, retire | — |
| Documents des bus | `passenger_transport/bus-documents` | bus_id, entity_id, kind | — | — |
| Chauffeurs et hôtesses | `passenger_transport/crew-members` | contact_id, entity_id, full_name, is_active, role | — | — |
| Classes de voyage | `passenger_transport/classes` | code, entity_id, is_active, name | — | — |
| Plans de places | `passenger_transport/layouts` | code, entity_id, is_active, name | — | — |

## Événements émis

- `passenger_transport.bus.unavailable`
- `passenger_transport.cash.gap`
- `passenger_transport.cash.validated`
- `passenger_transport.parcel.arrived`
- `passenger_transport.parcel.delivered`
- `passenger_transport.parcel.uncollected`
- `passenger_transport.ticket.cancelled`
- `passenger_transport.ticket.sold`
- `passenger_transport.trip.arrived`
- `passenger_transport.trip.cancelled`
- `passenger_transport.trip.delayed`
- `passenger_transport.trip.departed`
