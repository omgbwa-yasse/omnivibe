# 37 Tableaux de bord — Traçabilité

| F | Règles | Paramètres | Activités | Service | Endpoint | Écran | Tests |
|---|--------|------------|-----------|---------|----------|-------|-------|
| F01 | RG01 | — | — | `omni.indicators.visible` | `GET dashboards/indicators` | Ajouter un widget | `test_f01_*`, `test_rg01_*`, `test_catalogue_and_value` |
| F02 | RG03, RG08 | — | A01, A12 | `create/rename/archive/restore/delete_dashboard` | `boards`, `…/archive`, `…/restore` | Liste, fiche | `test_f02_*`, `test_rg03_*`, `test_rg08_*` |
| F03 | RG02, RG05 | P01 | A02, A03 | `add/update/remove_widget`, `reorder_widgets` | `boards/{id}/widgets`, `widgets/{id}`, `boards/{id}/reorder` | Fiche | `test_rg02_*`, `test_rg05_*`, `test_f03_*` |
| F04 | RG01, RG04, RG06 | — | A04, A05 | `render_dashboard` | `GET boards/{id}` | Fiche | `test_f04_*`, `test_rg04_tone`, `test_rg06_*` |
| F05 | RG03 | — | A06, A11 | `share_dashboard`, `copy_dashboard` | `…/share`, `…/copy` | Panneau de la fiche | `test_f05_*`, `test_private_*` |
| F06 | — | — | — | `selectors.home`, `set_default` | `dashboards/home`, `…/set-default` | `/dashboards` | `test_f06_*`, `test_home_and_set_default` |
| F07 | — | P02, P03 | A08, A10 | `take_snapshots`, `purge`, `previous_value` | — (tâche `dashboards_daily`) | Tendance, courbe | `test_f07_*`, `test_p02_*` |
| F08 | RG01, RG07 | P04 | A07, A09 | `create_alert`, `evaluate_alerts` | `dashboards/alerts` | `/dashboards/alerts` | `test_f08_*`, `test_alerts_api` |
| F09 | RG01 | — | — | `WidgetViewSet.csv` | `GET widgets/{id}/csv` | — (API) | `test_dashboard_flow` |
| F10 | — | P01 | — | `defaults.install` | commande `dashboards_defaults` | — | `test_f10_*`, `test_c02_*` |
| R01 | — | — | — | `UsageView` | `GET dashboards/reports/usage` | — | `test_usage_report_is_for_admins` |
