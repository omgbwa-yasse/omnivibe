# 65 Transit / logistique — Traçabilité (v0.2)

| Fonctionnalité | Règles | Paramètres | Service | Tests |
|---|---|---|---|---|
| F02 Cotation | RG09, RG10 | P05, P06 | `guard_send_quote`, `effect_accept_quote` | `test_rg10_quotation_opens_file` |
| F04 Documents | RG07 | — | `guard_declare`, `missing_documents` | `test_rg07_regime_documents_block_declaration` |
| F05 Poids taxable | RG08 | P10, P11 | `chargeable_weight` | `test_rg08_chargeable_weight` |
| F07 Franchises | RG01, RG04, RG11, RG12 | P02, P03 | `demurrage`, `storage`, `detention` | `test_rg04_*`, `test_rg11_rg12_*`, `test_rg01_iso6346` |
| F08 Douane | RG02, RG03 | — | `assess`, `guard_release` | `test_rg02_*` |
| F09 Provisions | RG13 | P07 | `guard_pay`, `balance` | `test_rg13_advance_must_cover_duties` |
| F11, F12 | RG14, RG15 | — | `effect_done_subcontract`, `guard_deliver_haulage` | `test_rg15_haulage_pod_and_rg14_subcontract` |
| F13 Clôture | RG05, RG18 | P04 | `guard_close`, `margin` | `test_rg02_rg03_duties_release_and_rg05_invoice` |
| F14 Litiges | RG16 | P09 | `guard_settle_claim`, `late_notice` | `test_rg16_claim` |
| F15 Alertes | RG17 | P08 | `free_time_alerts`, `daily` | `test_rg17_free_time_alert` |
| Incoterms | RG09 | — | `validate_shipment`, `incoterm_split` | `test_rg09_incoterm_sea_only` |
