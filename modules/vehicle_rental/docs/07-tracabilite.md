# 63 Location de véhicules — Matrice de traçabilité (v0.2)

| F | Règles | Paramètres | Activités | Service | Endpoint | Écran `/apps/vehicle_rental` | Tests (`tests/test_vehicle_rental.py`) |
|---|---|---|---|---|---|---|---|
| F01 | RG10 | — | A01 | `one_way_fee` | `routes`, `branches` | Agences, Allers simples | `test_rg09_rg10_quote_options_and_one_way` |
| F02 | RG08 | — | A01 | `day_rate`, `rental_price` | `categories`, `seasons`, `duration-bands` | Référentiels | `test_rg08_seasons_and_duration_bands` |
| F03 | RG09 | — | A01 | `option_amount`, `validate_option` | `extras`, `options` | Options | `test_rg09_…`, `test_rg14_…` |
| F04 | RG03, RG08–RG10 | P04 | A01 | `quote` | (service) | — | `test_rg09_…` |
| F05 | RG02, RG11 | P06 | A04 | `check_driver`, `refuse_driver` | `drivers/{id}/refuse` | Conducteurs | `test_rg02_rg11_driver_checks` |
| F06 | RG01, RG20 | P01, P15 | A02, A03 | `validate_reservation`, `guard_confirm`, `daily` | `reservations/{id}/confirm` | Réservations | `test_rg01_…`, `test_daily_…` |
| F07 | RG01, RG02, RG10, RG11 | P02 | A04 | `convert`, `validate_agreement`, `validate_additional` | `reservations/{id}/convert`, `additional-drivers` | Contrats | `test_full_rental_…`, `test_additional_driver_checked` |
| F08 | RG05, RG12, RG13, RG17, RG19 | P07, P09, P14 | A05, A06 | `guard_open`, `effect_open`, `sign` | `agreements/{id}/open`, `inspections/{id}/sign` | Contrats, États des lieux | `test_full_rental_…`, `test_rg12_…`, `test_rg17_…` |
| F09 | RG03, RG04, RG06, RG14 | P03, P04, P11 | A08, A09 | `price`, `guard_return` | `agreements/{id}/return` | Contrats | `test_full_rental_…`, `test_rg14_…`, `test_settings_p11_…` |
| F10 | RG15 | P12 | A07 | `extend` | `agreements/{id}/extend` | Prolongations | `test_rg15_extension` |
| F11 | RG14 | P11 | A12 | `charge_damage`, `waive_damage`, `repair_damage` | `damages/{id}/…` | Dommages | `test_rg14_…` |
| F12 | RG13 | P08, P09 | A11 | `release_deposit`, `retain_deposit`, `daily` | `deposits/{id}/…` | Cautions | `test_rg13_…`, `test_daily_…` |
| F13 | RG16 | P10 | A15 | `validate_fine`, `guard_recharge` | `fines/{id}/recharge` | Contraventions | `test_rg16_…` |
| F14 | RG17 | — | A19 | `validate_transfer`, `guard_depart`, `guard_arrive` | `transfers/{id}/…` | Transferts | `test_rg17_…` |
| F15 | RG18, RG19 | P13, P16 | A17, A18 | `start_downtime`, `close_downtime`, `on_garage_delivered` | `vehicles/{id}/maintenance`, `downtimes/{id}/close` | Immobilisations | `test_rg18_downtime_to_garage_and_back` |
| F16 | RG18 | — | — | `guard_to_insurer`, `effect_close_incident` | `incidents/{id}/…` | Sinistres | `test_incident_…` |
| F17 | RG12 | P07 | — | `documents_valid` | `documents` | Documents | `test_rg12_…` |
| F18 | RG20, RG21 | P15, P17 | — | `daily`, `utilisation`, `revenue`, `damage_recovery`, `availability`, `dashboard.py` | `_dashboard` | Tableau de bord | `test_reports`, `test_daily_…` |
| Droits, cloisonnement | — | — | — | `urls.guard`, socle | toutes | — | `test_forbidden_…`, `test_api_…` |
