# 66 Microfinance — Matrice de traçabilité

| F | Règles | Paramètres | Activités | Service | Endpoint | Tests (`tests/test_microfinance.py`) |
|---|--------|-----------|-----------|---------|----------|--------------------------------------|
| F01 | — | P01 | A01 | `validate_member` | `members` | `test_contract_defaults_isolation` |
| F02 | RG15 | P12 | A03 | `subscribe_shares` | `members/{id}/subscribe-shares` | `test_rg19_*` |
| F03 | RG19, RG20, RG34 | P11, P22, P23 | A04, A05 | `guard_admit`, `guard_leave` | `members/{id}/admit`, `/leave` | `test_rg19_*`, `test_rg20_*`, `test_rg34_groups` |
| F04 | RG20, RG34 | P22 | — | `validate_group_membership`, `validate_beneficiary` | `group-members`, `beneficiaries` | `test_rg34_groups` |
| F05 | RG01, RG02 | P02 | — | `validate_savings`, `guard_close_account` | `savings`, `/close` | `test_rg20_*` |
| F06 | RG02–RG05, RG21, RG29 | P16, P24 | B02 | `post_savings`, `break_deposit`, `reverse_transaction` | `savings/{id}/deposit`, `/withdraw`, `/break-deposit`, `savings-transactions/{id}/reverse` | `test_rg02_*`, `test_rg05_*`, `test_rg21_*`, `test_rg29_reversal` |
| F07 | — | P05 | A5 | `accrue_interest` | commande `microfinance_accrue` | `test_f04_interest_idempotent` |
| F08 | RG15–RG17 | P16, P17 | B01–B08 | `validate_session`, `guard_close_session`, `guard_validate_session`, `validate_transfer`, `guard_receive_transfer` | `cash-sessions`, `cash-transfers` | `test_rg15_rg16_*`, `test_rg17_cash_transfer` |
| F09 | RG07, RG10, RG18, RG22, RG25–RG27, RG34, RG36 | P06, P14, P15, P18 | C01–C04 | `validate_loan`, `validate_analysis`, `validate_guarantee`, `guard_submit` | `loans`, `analyses`, `guarantees`, `loans/{id}/submit` | `test_rg07_rg22_rg26_submission`, `test_rg10_rg25_exposure`, `test_reports_and_api` |
| F10 | RG09, RG11–RG13, RG23, RG24, RG35 | P04, P07, P19, P25 | C05, C06 | `guard_approve`, `decide`, `guard_close_committee` | `loans/{id}/approve`, `committees/{id}/decide`, `/close` | `test_rg12_rg23_*`, `test_rg24_*` |
| F11 | RG05, RG18, RG37 | — | C08 | `guard_disburse`, `build_schedule` | `loans/{id}/disburse` | `test_rg18_schedules`, `test_f06_*` |
| F12 | RG14, RG29 | P08, P09 | C09 | `repay`, `reverse_repayment` | `loans/{id}/repay`, `repayments/{id}/reverse` | `test_f06_disburse_net_*`, `test_rg29_repayment_reversal` |
| F13 | RG32 | — | A5 | `run_standing_orders` | `standing-orders` | `test_rg32_standing_order_and_daily` |
| F14 | RG28 | P20, P21 | C11 | `reschedule` | `loans/{id}/reschedule` | `test_rg28_reschedule` |
| F15 | RG26 | P26 | C12 | `validate_recovery`, `check_promises`, `guard_realize` | `recovery-actions`, `guarantees/{id}/realize` | `test_promises_checked`, `test_rg13_*` |
| F16 | RG13 | P10 | C13 | `guard_write_off`, `effect_write_off` | `loans/{id}/write-off` | `test_rg13_write_off_realize_and_recovery` |
| F17 | RG30 | — | D02, D04 | `compute_provisions`, `guard_validate_provisions` | `provision-runs/{id}/compute`, `/validate` | `test_rg30_provision_runs` |
| F18 | RG31 | — | — | `post_ledger` | — | `test_rg31_postings_to_accounting` |
| F19 | — | — | — | `portfolio` … `regulatory`, `run_report` | `reports/{r01…r10}`, `_dashboard` | `test_reports_and_api` |
| F20 | RG21, RG32, RG33 | P13 | A5 | `daily`, `mark_dormant`, `renew_term_deposits` | commande `microfinance_daily` | `test_rg21_dormancy`, `test_rg32_*`, `test_rg33_*` |
| Config | — | P16 | — | contrôles C01–C05 | `/configuration/status` | `test_configuration_checks_c01_c05` |

RG33 : `test_rg33_term_deposit_renewal`. RG36 (calcul vérifié indirectement dans `test_f06_disburse_net_*`, assurance = 2 500).
Couverture mesurée : `services.py` 90 %, module 93 %.
