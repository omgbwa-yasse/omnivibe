# 98 — Traçabilité

| Règle | Code | Test |
|-------|------|------|
| RG01, RG02, RG23 | `fee_for`, `validate_transfer`, `quote` | `test_rg01_rg02_rg23_prices_limits_kyc` |
| RG03, RG14 | `rate_for`, `publish_rate`, `validate_rate` | `test_rg03_rg14_published_rates` |
| RG05, RG08, RG09, RG16 | `send`, `pay_out`, `move_float` | `test_f02_f03_send_pay_and_commission` |
| RG07 | `pay_out`, `unblock` | `test_rg07_wrong_codes_block_then_unblock` |
| RG04, RG06 | `move_float`, `guard_release` | `test_rg04_float_and_rg06_aml_hold` |
| RG10, RG19 | `effect_cancel`, `expire_transfers`, `refund_expired` | `test_rg10_cancel_and_rg19_expiry` |
| RG20 | `validate_amendment`, `guard_apply_amendment` | `test_rg20_amendment` |
| RG11, RG12, RG15 | `validate_exchange`, `guard_cancel_exchange` | `test_f05_exchange_rg11_rg12_rg15` |
| RG17, RG18 | `guard_approve_request`, `validate_count`, `guard_validate_count` | `test_rg17_float_request_rg18_count` |
| RG24 | `validate_agent`, `guard_terminate`, `daily` | `test_rg24_network` |
| RG21, RG22 | `compute_statement`, `compute_settlement`, `guard_settle` | `test_rg21_statement_rg22_settlement` |
| R01–R08, P11 | `run_report` | `test_reports_and_settings` |
