# 24 Marketing — Traçabilité

| Fonctionnalité | Règles | Paramètres | Service | Endpoint | Tests |
|----------------|--------|------------|---------|----------|-------|
| F01 | RG03 | — | `validate_subscription`, `subscribe` | `marketing/subscriptions` | `test_rg03_subscribe_interface` |
| F02 | RG04, RG05 | — | `unsubscribe`, `add_suppression`, `mark_bounced` | `marketing/u/<jeton>`, `/suppress`, `/mark-bounced` | `test_rg05_*`, `test_rg04_*` |
| F03 | RG02 | — | `validate_segment`, `segment_queryset`, `count_segment` | `marketing/segments`, `/count` | `test_rg02_*` |
| F04 | RG12 | — | `template_preview`, `render` | `marketing/templates`, `/preview` | `test_f07_*` |
| F05 | RG06, RG07 | P08 | `validate_campaign`, `check_ready` | `marketing/campaigns` | `test_rg06_*`, `test_rg07_*` |
| F06 | RG09, RG10 | P01, P02 | `guard_submit`, `guard_approve` | `/submit`, `/approve`, `/reject` | `test_rg09_*` |
| F07 | RG10, RG11, RG13 | P03–P05, P09, P10 | `guard_schedule`, `guard_send`, `effect_send`, `audience`, `send_due` | `/schedule`, `/send`, `/preview-audience` | `test_f07_*`, `test_rg03_consent_*`, `test_rg11_*`, `test_rg10_*` |
| F08 | RG08 | P06 | `pick_winner`, `duplicate` | `/pick-winner`, `/duplicate` | `test_rg08_*` |
| F09 | RG14 | P09, P10 | `track_open`, `track_click`, `stats` | `marketing/t/o/…`, `marketing/t/c/…`, `/stats` | `test_rg14_*` |
| F10 | RG14 | P07 | `track_click` → `crm.create_lead` | — | `test_rg14_*` |
| F11 | RG15 | — | `refresh_stats`, `stats` | `marketing/costs`, `/stats` | `test_rg14_*` |
| F12 | RG16–RG18 | P02, P11 | `validate_content`, `guard_content_approve`, `guard_publish`, `record_results`, `calendar` | `marketing/contents`, `marketing/calendar` | `test_rg16_rg17_*`, `test_api_calendar_*` |

Transverse : `test_contract_defaults_events`, `test_t10_isolation`, `test_rg01_*`.
