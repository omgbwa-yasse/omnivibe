# Traçabilité — Marchés publics

| Fonctionnalité | Règles | Service | Tests |
|---|---|---|---|
| F01 | RG02 | `matches`, `announce` | `test_rg02_*` |
| F02 | RG01, RG18 | `notice_rules`, `import_notices` | `test_rg01_*`, `test_rg18_*` |
| F03 | RG03, RG04 | `answer`, `bid_rules`, `guard_go` | `test_rg03_*`, `test_rg04_*` |
| F04 | RG05, RG06 | `fill_file`, `guard_piece_ready` | `test_rg05_*`, `test_rg06_*` |
| F05, F06 | RG07 | `missing`, `build_package` | `test_rg07_*`, `test_f06_*` |
| F07 | RG08, RG18 | `compute`, `apply_margin`, `import_prices` | `test_rg08_*`, `test_rg18_*` |
| F08 | RG07, RG09, RG10 | `partner_rules`, `guarantee_rules`, `guard_issue` | `test_rg07_*`, `test_rg09_*`, `test_rg10_*` |
| F09 | RG11 | `guard_submit` | `test_rg11_*` |
| F10 | RG13 | `guard_win`, `effect_win`, `guard_lose` | `test_rg13_*` |
| F11 | RG12 | `working_days`, `appeal_rules` | `test_rg12_*` |
| F12 | RG14 à RG17 | `refresh`, `on_order`, `statement_rules`, `acceptance_rules` | `test_rg14_*` à `test_rg17_*` |
| Alertes | N03 à N08 | `daily` | `test_daily_*` |
