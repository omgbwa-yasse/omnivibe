# 48 Gestion locative — Traçabilité (v0.2)

| Fonctionnalité | Règles | Paramètres | Service | Tests |
|---|---|---|---|---|
| F01 Patrimoine | RG01 | — | `validate_property` | `test_rg11_settlement_with_building_share_and_credit` |
| F02 Mandats | RG12 | P14 | `validate_mandate`, `end_mandate` | `test_rg12_rg13_owner_statement` |
| F03 Baux | RG01, RG07, RG09, RG14 | P05, P08 | `guard_activate`, `guard_end` | `test_rg09_*`, `test_rg01_*`, `test_rg07_*`, `test_rg14_*` |
| F04 Appels | RG02–RG04 | P03, P06 | `issue_rent_call`, `cancel_call` | `test_rg02_rg03_rg04_*` |
| F05 États des lieux | RG09 | P05 | `copy_entry_items`, `compare_inspections` | `test_rg09_inspection_comparison_and_motivated_deductions` |
| F06 Encaissements | RG05 | P02, P15 | `receive_payment`, `pay_rent` | `test_rg05_*`, `test_api_v02_payments_and_rights` |
| F07 Relances | RG10 | — | `send_reminders` | `test_rg10_graduated_reminders_once_per_level_with_fee` |
| F08 Révision | RG06 | P09 | `index_rent` | `test_rg06_*` |
| F09 Charges | RG11 | P13 | `compute_settlement`, `settle_charges` | `test_rg11_*` |
| F10 Dépôt | RG08 | P04, P10, P11, P12 | `guard_end`, `deduct_degradations`, `refund_deposit` | `test_rg08_deposit_cap`, `test_rg09_*`, `test_rg14_*` |
| F11 Incidents | RG15 | — | `validate_incident`, `effect_close_incident` | `test_rg15_warranty_and_tenant_repair` |
| F12 Relevés | RG13 | P16 | `build_statement`, `guard_validate_statement`, `guard_pay_statement` | `test_rg12_rg13_owner_statement` |
| F13 Rapports | — | P11 | `arrears`, `rent_roll`, `deposits_held`, `daily` | `test_arrears_report`, `test_daily_and_reports` |
