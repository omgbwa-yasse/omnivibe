# 64 Transport de voyageurs — Traçabilité

| F | Règles | Paramètres | Service | Endpoint | Tests |
|---|---|---|---|---|---|
| F01 | RG03 | — | `segment`, `fare` | `stations`, `lines`, `stops`, `fares` | `test_rg01_rg03_…` |
| F02 | RG11 | P16 | `generate_trips` | `timetables/{id}/generate` | `test_rg11_…` |
| F03 | RG01–RG03, RG09, RG17 | P02, P03, P10 | `sell_ticket` | `trips/{id}/sell` | `test_rg01_…`, `test_rg03_rg17_…`, `test_rg09_…`, `test_api_isolation` |
| F04 | RG13 | P12 | `hold_seat`, `sell_hold` | `trips/{id}/hold`, `holds/{id}/sell` | `test_rg13_…` |
| F05 | RG04, RG06 | P04, P05 | `guard_cancel_ticket`, `effect_cancel_trip` | `tickets/{id}/cancel` | `test_rg04_rg06_…` |
| F06 | RG10 | P11, P13–P15 | `validate_crew`, `guard_depart` | `crew` | `test_rg10_…` |
| F07 | RG12 | P25 | `documents_missing`, `validate_trip` | `trips/{id}/depart` | `test_rg12_…` |
| F08 | RG05 | — | `scan`, `effect_depart`, `manifest` | `trips/{id}/scan`, `…/manifest` | `test_rg05_…` |
| F09 | RG14 | P17, P18 | `validate_baggage`, `pay_baggage` | `baggage` | `test_rg14_…` |
| F10 | RG07, RG08, RG16 | P06–P08, P20–P22, P26 | `validate_parcel`, `guard_deliver_parcel`, `track` | `parcels`, `parcel-events` | `test_rg07_rg08_rg16_…` |
| F11 | RG15 | P19 | `validate_remittance`, `guard_validate_remittance` | `remittances` | `test_rg15_…` |
| F12 | RG18 | P23 | `validate_complaint`, `guard_answer` | `complaints` | `test_complaint_…` |
| F13 | — | — | `validate_incident`, `trip_result` | `incidents`, `expenses` | `test_complaint_…`, `test_reports` |
| F14 | RG19 | P24 | `guard_maintenance`, `effect_maintenance`, `on_garage_delivered` | `buses/{id}/maintenance` | `test_rg19_…` |
| F15 | — | — | `load_factor`, `cash_gaps`, `driving_time`, `daily` | `_dashboard` | `test_reports` |
