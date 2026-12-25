# 07 — Matrice de traçabilité (module 36)

| Fonctionnalité | Règles | Paramètres | Service | Endpoint | Écran | Tests |
|----------------|--------|------------|---------|----------|-------|-------|
| F01 Référentiels | — | — | `vehicles.save_reference`, `defaults.install` | `GET /fleet/references`, `POST /fleet/references/{vehicle_types,document_types,zones}` | `/fleet/settings` | `test_defaults_and_checks`, `test_references_and_vehicle` |
| F02 Véhicules | RG02, RG13 | — | `create_vehicle`, `update_vehicle`, `set_availability`, `retire_vehicle` | `GET/POST /fleet/vehicles`, `PATCH /fleet/vehicles/{id}`, `POST …/{available,unavailable,retire}` | `/fleet/vehicles`, `/fleet/vehicles/{id}` | `test_f02_vehicle_rules`, `test_rg03_rg04_rg05_assignment_checks` |
| F03 Chauffeurs | RG04 | P03 | `save_driver` | `GET/POST /fleet/drivers` | `/fleet/vehicles` | `test_rg03_rg04_rg05_assignment_checks` |
| F04 Documents | RG03 | P03, P08 | `add_document`, `selectors.document_problems` | `POST …/document` | fiche véhicule | `test_rg03_…`, `test_f08_service_and_f13_reminders` |
| F05 Relevés | RG15 | — | `usage.add_reading`, `record_km` | `POST …/reading` | fiche véhicule | `test_f06_fuel_and_anomaly` |
| F06 Carburant | RG10, RG15 | P04 | `usage.add_fuel` | `POST …/fuel` | fiche véhicule | `test_f06_fuel_and_anomaly` |
| F07 Dépenses, sinistres | — | — | `add_expense`, `report_incident`, `close_incident` | `POST …/{expense,incident}`, `POST /fleet/incidents/{id}/close` | fiche véhicule | `test_f06_fuel_and_anomaly` |
| F08 Entretiens | RG11 | P06, P07 | `save_service`, `service_done` | `POST …/{service,service-done}` | fiche véhicule | `test_f08_service_and_f13_reminders` |
| F09 Livraisons | RG01, RG07, RG12 | P01, P05 | `deliveries.create_delivery`, `update_delivery`, `cancel_delivery`, `reschedule` | `GET/POST /fleet/deliveries`, `PATCH /fleet/deliveries/{id}`, `POST …/{cancel,reschedule}` | `/fleet`, `/fleet/deliveries/{id}` | `test_rg06_capacity`, `test_p10_signature_and_rg12_attempts` |
| F10 Tournées | RG03–RG06, RG09 | P02, P08 | `rounds.create_round`, `add_deliveries`, `remove_delivery`, `reorder`, `start_round`, `complete_round`, `cancel_round` | `GET/POST /fleet/rounds`, `POST /fleet/rounds/{id}/{add,remove,reorder,start,complete,cancel}` | `/fleet/rounds`, `/fleet/rounds/{id}` | `test_f10_f11_round_flow`, `test_cancel_round_releases_deliveries`, `test_round_flow_masking_and_tracking` |
| F11 Exécution | RG08 | P10 | `deliveries.deliver`, `fail` | `POST /fleet/deliveries/{id}/{deliver,fail}`, `GET /fleet/my` | `/fleet/my` | `test_f10_f11_round_flow`, `test_p10_signature_and_rg12_attempts` |
| F12 Suivi public | RG14 | P09 | `deliveries.track` | `GET /fleet/track/{code}` (sans connexion) | — | `test_visibility_and_tracking`, `test_round_flow_masking_and_tracking` |
| F13 Rappels | — | P03, P06, P07 | `followup.daily` (commande `fleet_daily`) | — | notifications | `test_f08_service_and_f13_reminders` |
| F14 Rapports | — | — | `selectors.report_*`, `indicators.py` | `GET /fleet/reports/{costs,deliveries,compliance,rounds}` | `/fleet/settings` | `test_f10_f11_round_flow`, `test_f06_fuel_and_anomaly` |
| Cloisonnement, masquage | — | — | `selectors.visible_*`, `serializers._full` | toutes | — | `test_visibility_and_tracking`, `test_round_flow_masking_and_tracking` |

Contrôles : C01 `patterns_valid`, C02 `has_types`, C03 `has_vehicle`, C04 `has_driver` (`test_defaults_and_checks`).
