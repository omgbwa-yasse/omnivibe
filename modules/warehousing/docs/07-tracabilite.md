# 92 Entrepôt pour tiers — Traçabilité (v0.2)

| Fonctionnalité | Règles | Paramètres | Service | Tests |
|---|---|---|---|---|
| F01, F06 Emplacements, rangement | RG01, RG10 | — | `can_store`, `suggest_location` | `test_rg01_*`, `test_rg09_*_rg10_guided_putaway` |
| F04, F05 Réception, écarts | RG02, RG09 | P05, P06 | `guard_receive` | `test_rg09_discrepancies_quarantine_and_rg10_guided_putaway` |
| F08, F09 Commandes | RG02, RG03, RG05, RG11 | — | `allocate`, `pick_task` | `test_rg02_fefo_rg03_rg05`, `test_rg11_reservation_short_pick_and_cancel`, `test_rg02_min_shelf_life_at_shipping` |
| F10, F11 Vagues, SSCC | RG08, RG11, RG15 | P07, P10 | `guard_release_wave`, `sscc_for` | `test_rg11_wave_and_rg15_parcels_sscc`, `test_rg08_*` |
| F07 Blocages | RG14 | — | `hold_unit`, `release_unit` | `test_rg14_hold_blocks_allocation` |
| F12 Inventaires | RG12 | P08, P09 | `guard_validate_count` | `test_rg12_cycle_count` |
| F13 Facturation | RG04, RG06, RG07, RG13, RG16 | — | `bill_period` | `test_rg04_rg06_rg07_billing`, `test_rg13_rg16_services_and_minimum` |
