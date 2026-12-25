# API REST — module historical_archives

Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, `limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée (archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : `GET /api/v1/vertical/historical_archives/schema`.

| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |
|---|---|---|---|---|
| Unités de description | `historical_archives/units` | access_rule_id, accession_id, container_id, creator_id, entity_id, level_id, parent_id, reference_code, status, title | validate, publish, withdraw, reopen | finding_aid, add_terms |
| Indexation | `historical_archives/unit-index` | entity_id, term_id, unit_id | — | — |
| Producteurs (ISAAR) | `historical_archives/creators` | contact_id, entity_id, identifier, kind, name | — | — |
| Relations entre producteurs | `historical_archives/creator-relations` | creator_id, description, entity_id, related_id | — | — |
| Registre des entrées | `historical_archives/accessions` | creator_id, date, description, entity_id, method, number, source_id, status, title | receive, process, refuse | — |
| Bordereaux de versement | `historical_archives/transfer-slips` | accession_id, creator_id, entity_id, number, parent_unit_id, proposed_on, source, status | receive, check, accept, integrate, refuse | — |
| Lignes de bordereau | `historical_archives/transfer-lines` | entity_id, fixity, medium_type_id, slip_id, title, unit_id | — | — |
| Éliminations (tri) | `historical_archives/weedings` | accession_id, description, entity_id, number, status | approve, destroy, reject | — |
| Bâtiments | `historical_archives/buildings` | code, entity_id, name | — | — |
| Salles | `historical_archives/rooms` | building_id, code, entity_id, kind, name | — | — |
| Rayonnages | `historical_archives/shelves` | code, entity_id, name, room_id | — | occupancy |
| Contenants | `historical_archives/containers` | accession_id, barcode, code, container_type_id, entity_id, shelf_id, status | — | move |
| Relevés climatiques | `historical_archives/environment` | entity_id, out_of_range, room_id | — | — |
| Chariots | `historical_archives/carts` | entity_id, name, owner_id | — | add, move, clear |
| Contenu des chariots | `historical_archives/cart-entries` | carrier_id, cart_id, container_id, entity_id, unit_id | — | — |
| Supports | `historical_archives/carriers` | barcode, condition, container_id, entity_id, extraction, label, location_status, medium_type_id, unit_id | — | extraction_failed |
| Fichiers numériques | `historical_archives/digital-objects` | carrier_id, derived_from_id, entity_id, file_format_id, fixity_ok, origin, unit_id | — | verify |
| Contrôles d'intégrité | `historical_archives/fixity-checks` | digital_object_id, entity_id, ok | — | — |
| Migrations et préservation | `historical_archives/preservation` | carrier_id, entity_id, result_id, source_id, status, target_format_id | complete, fail, cancel | — |
| Constats d'état | `historical_archives/condition-reports` | carrier_id, condition, entity_id, priority | — | — |
| Traitements de conservation | `historical_archives/treatments` | carrier_id, description, entity_id, report_id, status, treatment_type_id | start, finish, cancel | — |
| Prêts pour exposition | `historical_archives/loans` | borrower_id, entity_id, number, status | approve, send, receive_back, refuse | — |
| Supports prêtés | `historical_archives/loan-items` | carrier_id, entity_id, loan_id | — | — |
| Lecteurs | `historical_archives/readers` | card_number, category_id, contact_id, entity_id, status | suspend, reactivate | — |
| Communications | `historical_archives/requests` | carrier_id, entity_id, number, reader_id, status, unit_id, wanted_on | approve, deliver, receive_back, refuse, cancel | — |
| Reproductions | `historical_archives/reproductions` | entity_id, number, reader_id, reproduction_type_id, status, unit_id | deliver, refuse | — |
| Niveaux de description | `historical_archives/levels` | code, entity_id, name | — | — |
| Types de supports | `historical_archives/medium-types` | code, entity_id, family, is_active, name | — | — |
| Délais de communicabilité | `historical_archives/access-rules` | code, entity_id, name | — | — |
| Thésaurus | `historical_archives/terms` | broader_id, code, entity_id, is_active, kind, name | — | — |
| Types de contenants | `historical_archives/container-types` | code, entity_id, name | — | — |
| Formats de fichiers | `historical_archives/file-formats` | code, entity_id, migrate_to_id, name, preservation_risk | — | — |
| Catégories de lecteurs | `historical_archives/reader-categories` | code, entity_id, name | — | — |
| Types de traitements | `historical_archives/treatment-types` | code, entity_id, name | — | — |
| Types de reproductions | `historical_archives/reproduction-types` | code, entity_id, name | — | — |

## Événements émis

- `historical_archives.accession.processed`
- `historical_archives.accession.received`
- `historical_archives.carrier.extracted`
- `historical_archives.deposit.ending`
- `historical_archives.environment.alert`
- `historical_archives.fixity.failed`
- `historical_archives.loan.out`
- `historical_archives.loan.returned`
- `historical_archives.preservation.done`
- `historical_archives.reading.delivered`
- `historical_archives.reading.overdue`
- `historical_archives.reading.returned`
- `historical_archives.transfer.accepted`
- `historical_archives.transfer.checked`
- `historical_archives.transfer.integrated`
- `historical_archives.transfer.received`
- `historical_archives.transfer.refused`
- `historical_archives.treatment.done`
- `historical_archives.unit.published`
- `historical_archives.unit.withdrawn`
- `historical_archives.weeding.done`
