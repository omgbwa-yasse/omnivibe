# 07 — Traçabilité du module 78

| F | Règles | Paramètres | Service | Endpoint | Écran | Tests |
|---|--------|------------|---------|----------|-------|-------|
| F01–F04 | T6 | — | référentiels | `shifts/shift-types`, `posts`, `teams`, `cycles`, `requirements` | Configuration | `test_t6_used_shift_type_locked` |
| F05 | RG15 | P01, P11 | `create_roster` | `POST shifts/rosters` | Plannings | `test_f05_rg15_and_overlapping_rosters` |
| F06 | RG01–RG04 | — | `add_shift`, `update_shift`, `cancel_shift` | `rosters/{id}/shifts`, `shifts/{id}` | Plannings (grille) | `test_f06_rg01_overlap_and_rg03_scope` |
| F07 | RG01–RG11 | — | `generate` | `rosters/{id}/generate` | Plannings (outils) | `test_f07_generate_from_cycle` |
| F08 | idem | — | `copy_week` | `rosters/{id}/copy-week` | Plannings (outils) | `test_f08_copy_week` |
| F09 | RG02, RG05–RG09 | P04–P10 | `rules.check`, `violations` | `rosters/{id}/issues`, `grid?check=true` | Plannings « Contrôler » | `test_f09_*` |
| F10 | RG14 | P02 | `publish`, `lock`, `reopen` | `rosters/{id}/publish|lock|reopen` | Plannings | `test_f10_*` |
| F11 | RG12, RG13 | P03 | `swap.*` | `shifts/swaps` | Mon planning, Échanges à valider | `test_f11_swap_flow_and_sod` |
| F12 | — | — | `my_shifts` | `shifts/me`, `shifts/colleagues` | Mon planning | `test_api_grid_rights_and_ics` |
| F13 | RG10 | P04, P09 | `reports.*` | `shifts/reports/{summary|coverage|hours}` | Rapports | `test_f13_reports` |
| F14 | — | — | `interop.to_csv`, `to_ics` | `rosters/{id}/export`, `shifts/me/ics` | Plannings, Mon planning | `test_api_grid_rights_and_ics` |
| F15 | idem F06 | — | `interop.import_shifts` | `rosters/{id}/import` | Plannings (outils) | `test_f15_import_simulation` |
| F16 | — | — | `handlers` | évènements `hr.*` | — | `test_f16_exit_cancels_future_shifts` |
| F17 | T11 | — | `defaults.install` | `shifts/config/defaults` | Configuration | `test_t11_defaults_idempotent` |

Limites connues : pas de test Playwright ; la grille ne déplace pas un quart par glisser-déposer (modifier = annuler puis ajouter, ou API `PATCH shifts/{id}`).
