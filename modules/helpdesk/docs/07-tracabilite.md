# 134 Helpdesk — Matrice de traçabilité

| F | Règles | Paramètres | Service | Endpoint | Tests |
|---|--------|------------|---------|----------|-------|
| F01 | RG01, RG03, RG04 | P01, P05 | `create_ticket` | `POST helpdesk/tickets` | `test_f01_*` |
| F02 | — | P07 | `assign_ticket` | `tickets/{id}/assign` | `test_f02_*` |
| F03 | RG05, RG06 | — | `start_ticket`, `add_comment` | `start`, `comments` | `test_f03_*`, `test_api_internal_comment_hidden` |
| F04 | RG07, RG08 | — | `wait_ticket`, `resume_ticket` | `wait`, `resume` | `test_f04_*` |
| F05 | — | — | `resolve_ticket` | `resolve` | `test_f05_*` |
| F06 | RG09 | P03, P08 | `close_ticket`, `auto_close` | `close` ; `helpdesk_daily` | `test_f06_*` |
| F07 | RG09 | P04 | `reopen_ticket` | `reopen` | `test_f07_*` |
| F08 | — | — | `cancel_ticket` | `cancel` | `test_f08_*` |
| F09 | RG04, RG08 | P05 | `_compute_due`, selectors | — | `test_f01_sla_*`, `test_f04_*` |
| F10 | RG02 | P02 | `create_asset` | `POST helpdesk/assets` | `test_f10_*` |
| F11 | RG10, RG13 | — | `assign_asset`, `return_asset`, `set_asset_status`, `retire_asset` | `assets/{id}/…` | `test_f11_*` |
| F12 | RG11, RG12 | — | `create_license`, `assign_seat`, `release_seat` | `licenses/…` | `test_f12_*` |
| F13 | — | P06 | `expiring_licenses` | `helpdesk_daily` | `test_f13_*` |
| F14 | — | — | `selectors.report_*` | `helpdesk/reports/{code}` | `test_reports` |

Écarts (version suivante) : problèmes et changements ITIL, import Excel du parc, écrans d'administration des catégories et règles SLA (API prête), outils MCP.
