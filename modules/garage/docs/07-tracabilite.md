# 49 Garage — Matrice de traçabilité (v0.2)

| F | Règles | Paramètres | Activités | Service | Endpoint | Écran `/apps/garage` | Tests (`tests/test_garage.py`) |
|---|---|---|---|---|---|---|---|
| F01 | RG05, RG20 | P05, P17, P19 | — | `validate_vehicle`, `vehicle_history` | `garage/vehicles`, `…/history` | Véhicules clients | `test_rg20_vin_and_plate`, `test_rg04_rg05_…` |
| F02 | RG19 | P14 | A01 | `validate_booking` | `garage/bookings` | Rendez-vous atelier | `test_rg19_booking_clash_and_arrival` |
| F03 | RG01 | P18 | A02 | `effect_arrive`, `new_order` | `garage/bookings/{id}/arrive` | Rendez-vous | `test_rg19_…` |
| F04 | RG02, RG18 | — | A03 | `checkin` | `garage/orders/{id}/checkin` | OR, Réceptions | `test_rg18_recall_matching`, `test_api_…` |
| F05 | RG01, RG03, RG11 | P01, P03, P18 | A08, A13 | `order_flow`, `guard_start` | `garage/orders/{id}/{action}` | Ordres de réparation | `test_rg01_…`, `test_rg03_…`, `test_rg11_…` |
| F06 | RG08, RG09 | P07, P08 | A05, A07, A12 | `make_quote`, `requote`, `accept_quote`, `guard_approve` | `garage/quotes/{id}/accept` | Devis | `test_rg08_…`, `test_rg09_…` |
| F07 | RG02, RG12 | P02, P04 | A04 | `validate_job`, `sync_job_line`, `add_catalogue_parts` | `garage/jobs` | Opérations | `test_f07_…`, `test_rg12_…` |
| F08 | RG10 | — | A09 | `clock_in`, `clock_out`, `finish_job`, `cancel_job` | `garage/jobs/{id}/clock-in` … | Opérations, Pointages | `test_rg10_…` |
| F09 | RG04, RG12 | — | A10 | `order_part`, `receive_part` | `garage/part-requests/{id}/…` | Pièces à commander | `test_rg12_…` |
| F10 | RG13 | P11 | — | `send_sublet`, `return_sublet` | `garage/sublets/{id}/…` | Sous-traitance | `test_rg13_…` |
| F11 | RG14 | P09, P10 | A14 | `quality_check` | `garage/orders/{id}/quality-check` | Contrôles qualité | `test_rg14_…` |
| F12 | RG06, RG07, RG15 | P06, P20 | A16 | `guard_deliver`, `effect_deliver` | `garage/orders/{id}/deliver` | OR, Garanties | `test_rg06_rg07_…` |
| F13 | RG16 | — | C4 | `validate_claim`, `effect_accept_claim` | `garage/claims/{id}/accept` | Retours sous garantie | `test_rg16_…` |
| F14 | RG17 | P12, P13 | N2 | `due_reminders`, `send_reminder`, `daily` | `garage/reminders/{id}/send` | Rappels d'entretien | `test_rg17_…` |
| F15 | RG01, RG20 | — | — | `open_repair_order` | (interface Python) | — | `test_interface_…` |
| F16 | RG15 | P15, P16 | L1 | `validate_loan`, `return_loan` | `garage/courtesy-loans/{id}/return` | Prêts de courtoisie | `test_rg15_…` |
| F17 | RG18 | — | R2 | `scan_recalls`, `match_recalls` | `garage/recalls/{id}/scan` | Campagnes de rappel | `test_rg18_…` |
| F18 | — | P14 | — | `workshop_load`, `productivity`, `dashboard.py` | `garage/_dashboard` | Tableau de bord | `test_r04_…`, `test_contract_and_defaults` |
| Droits, cloisonnement | — | — | — | `urls.guard`, socle | toutes | — | `test_api_…`, `test_unknown_transition_refused` |
