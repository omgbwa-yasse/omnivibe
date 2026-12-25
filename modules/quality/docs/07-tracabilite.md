# 38 Qualité — Traçabilité

| F | Règles | Paramètres | Activités | Service | Endpoint | Écran | Tests |
|---|--------|------------|-----------|---------|----------|-------|-------|
| F01 | — | — | A13 | `create_process`, `update_process` | `quality/processes` | Processus et objectifs | `test_f01_processes`, `test_processes_objectives_measurements` |
| F02 | RG11 | — | A13 | `create_objective`, `record_measurement` | `processes/{id}/objectives`, `objectives/{id}/measurements` | Processus et objectifs | `test_f02_*` |
| F03 | RG01, RG07, RG09 | P01 | A01 | `create_nonconformity` (interface publique) | `POST quality/nonconformities` | Non-conformités | `test_f03_*`, `test_rg09_visibility`, `test_lists_and_isolation` |
| F04 | RG02 | P03 | A02, A03 | `start_analysis`, `update_analysis` | `…/start-analysis`, `PATCH …/{id}` | Fiche NC | `test_f04_*`, `test_rg02_*`, `test_p03_*` |
| F05 | RG02, RG08 | P02, P04, P05 | A04 | `create_action` | `…/{id}/actions`, `POST quality/actions` | Fiche NC, Actions | `test_full_cycle_*`, `test_corrective_action_*`, `test_p05_*` |
| F06 | RG03 | — | A05, A06 | `start_action`, `complete_action` | `actions/{id}/start`, `…/complete` | Actions | `test_full_cycle_*`, `test_others_cannot_run_an_action`, `test_cancelled_action_*` |
| F07 | RG04, RG05 | P06 | A07, A08 | `verify_action`, `refresh_status`, `close_minor` | `actions/{id}/verify`, `…/close-minor` | Actions, fiche NC | `test_full_cycle_*`, `test_rg04_*`, `test_f07_*` |
| F08 | RG06 | — | A09 | `cancel_nonconformity`, `cancel_action` | `…/cancel` | Fiche NC | `test_f08_*` |
| F09 | RG10 | — | A11, A12 | `create_review`, `hold_review`, `add_decision` | `quality/reviews`, `…/hold`, `…/decisions` | Revues de direction | `test_f09_*`, `test_reviews_and_reports` |
| F10 | — | P07 | A10 | `remind_overdue` | commande `quality_daily` | — | `test_f10_*` |
| F11 | — | — | — | `report_*`, `indicators.py` | `quality/reports/{code}`, module 37 | En-tête, tableaux de bord | `test_reports`, `test_indicators_compute` |
| Défauts | — | — | — | `defaults.install` | commande `quality_defaults` | — | `test_defaults_*`, `test_configuration_checks` |

Indicateurs publiés pour le module 37 : `quality.open_nonconformities`, `nonconformities_declared`, `overdue_actions`,
`action_effectiveness`, `avg_closure_days`, `objectives_achieved`, `complaints` (droit `quality.report`).
