# 93 Coursier — Traçabilité (v0.2)

| Fonctionnalité | Règles | Paramètres | Service | Tests |
|---|---|---|---|---|
| F01, F02 Prix | RG01 | P02–P04, P09, P11, P12 | `quote`, `zone_fare` | `test_rg01_*` |
| F04 Affectation | RG02, RG03, RG09 | P05, P06, P13 | `guard_assign` | `test_rg02_*`, `test_rg09_cash_limit` |
| F03 Arrêts | RG08 | — | `path_km`, `complete_stop` | `test_rg08_stops` |
| F06, F07 Livraison, espèces | RG04, RG05, RG10 | P07, P10, P14 | `guard_deliver`, `remit` | `test_rg04_rg05_*`, `test_rg10_disputed_remittance` |
| F09 Incidents | RG06, RG17 | P08 | `guard_fail`, `guard_resolve_incident` | `test_rg06_failed_fee_rg17_events_and_live_tracking` |
| F10 Livreurs | RG14 | P19 | `guard_start_shift` | `test_rg14_expired_document_blocks_shift` |
| F08 Tournées | RG15 | — | `guard_start_route` | `test_rg15_route` |
| F11, F12, F13 | RG11, RG12, RG16 | P15, P16 | payouts, `validate_rating` | `test_rg11_rg12_payouts_and_rg16_rating` |
| F14 | RG18 | P17 | `anonymize` | `test_rg18_anonymize` |
