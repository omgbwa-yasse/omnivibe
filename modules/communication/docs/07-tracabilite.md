# 73 Communication — Traçabilité

| Fonctionnalité | Règles | Paramètres | Service | Endpoint | Écran | Tests |
|----------------|--------|------------|---------|----------|-------|-------|
| F01 | RG02–RG05 | P01–P03 | `receive` | `POST /communication/inbound/<clé>` | — | `test_rg02_*`, `test_rg03_*`, `test_rg04_*`, `test_public_inbound_webhook` |
| F02 | RG10 | P02 | `inbox_view`, `counts_for` | `GET /communication/inbox` | /communication/inbox | `test_api_inbox` |
| F03 | RG06–RG08 | — | `reply` | `POST conversations/{id}/reply` | Boîte de réception | `test_rg06_*`, `test_rg08_*` |
| F04 | — | — | `add_note` | `POST conversations/{id}/note` | Boîte de réception | `test_rg06_social_channel_manual_and_note` |
| F05 | RG04 | — | `assign` | `POST conversations/{id}/assign` | Fiche conversation | `test_rg04_*` |
| F06 | — | — | `to_lead` | `POST conversations/{id}/to_lead` | Fiche conversation | `test_f06_to_lead` |
| F07 | RG09–RG11 | P03, P04 | `conversation_flow`, `sweep` | `POST conversations/{id}/resolve` | Boîte de réception | `test_rg09_*`, `test_rg10_rg11_sweep` |
| F08–F10 | RG12, RG13 | P05–P07 | `press_flow` | `POST press-releases/{id}/publish` | /apps/communication | `test_rg12_rg13_press_release` |
| F11 | RG14, RG16 | — | `announcement_flow`, `acknowledge` | `GET /communication/feed` | /communication/feed | `test_rg14_rg16_*` |
| F12 | RG17 | — | `validate_asset` | `brand-assets` | /apps/communication | `test_rg17_brand_asset` |
| F13 | RG18 | — | `plan_progress` | `plans/{id}/progress` | /apps/communication | `test_rg18_plan_actions` |
