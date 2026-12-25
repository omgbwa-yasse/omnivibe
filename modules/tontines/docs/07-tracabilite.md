# 99 — Traçabilité

| Règles | Code | Test |
|--------|------|------|
| RG01, RG21 | `guard_start`, `validate_member`, `validate_tontine`, `validate_officer`, `pay_entry_fee` | `test_rg01_rg21_start` |
| RG02, RG03, RG05, RG06, RG11 | `contribute`, `guard_close`, `guard_pay_payout` | `test_rg02_rg03_rg05_rg06_rg11_session_cycle` |
| RG05, RG19, RG06 (P08), RG11 (P09) | `guard_close`, `_settle_debts`, `debts_report` | `test_rg05_rg19_debts_and_deduction` |
| RG22 | `record_attendance`, `guard_close` | `test_rg22_quorum` |
| RG04, RG07 | `bid`, `guard_close` | `test_rg04_rg07_auction_and_guarantor` |
| RG12, RG13 | `guard_approve_transfer`, `validate_swap`, `guard_approve_swap` | `test_rg12_hand_transfer_rg13_swap` |
| RG14 | `guard_exclude`, `settle_debts` | `test_rg14_exclusion_after_payout` |
| RG16, RG17 | `validate_loan`, `guard_disburse`, `repay_loan`, `check_loans` | `test_rg16_rg17_loans` |
| RG18 | `validate_aid`, `guard_pay_aid` | `test_rg18_aid` |
| RG20 | `compute_closing`, `effect_close_tontine`, `renew` | `test_rg20_closing_and_renewal` |
| R01–R05 | `report` | `test_reports_and_api` |
