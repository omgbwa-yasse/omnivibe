# 128 SST — Matrice de traçabilité

| F | Règles | Paramètres | Service | Endpoint | Écran | Tests |
|---|---|---|---|---|---|---|
| F01 | RG01 | — | `save_reference`, `save_zone` | `POST ohs/references`, `ohs/sites/{id}/zones` | /ohs/config | `test_f15_defaults_idempotent` |
| F02–F03 | RG02–RG04 | P06, P07 | `risks.*` | `ohs/hazards`, `ohs/hazards/export` | /ohs/risks | `test_f02_hazard_rg02_rg03_rg04_and_export` |
| F04 | RG05, RG06 | P01, P04, P13 | `report_incident` | `POST ohs/incidents` | /ohs | `test_f04_*`, `test_rg05_*`, `test_api_flow` |
| F05 | RG07 | — | `add_victim`, `update_victim` | `ohs/incidents/{id}/victim`, `ohs/victims/{id}` | /ohs/incidents/{id} | `test_sensitive_fields_masked` |
| F06 | RG08 | — | `save_investigation` | `…/investigation` | idem | `test_rg08_cause_tree` |
| F07 | RG09–RG11 | — | `declare`, `close_incident`, `dismiss_incident` | `…/declare`, `…/close`, `…/dismiss` | idem | `test_rg10_*`, `test_rg09_*` |
| F08 | RG12, RG13 | P12 | `add_action`, `sync_from_task` | `…/action`, `ohs/actions` | /ohs/actions | `test_rg10_*` |
| F09 | RG14 | P08 | `ppe.*` | `ohs/ppe` | /ohs/ppe | `test_f09_ppe` |
| F10 | RG15 | P03 | `inspections.*` | `ohs/inspections` | /ohs/inspections | `test_f10_inspection_rg15` |
| F11 | RG16–RG19 | P02, P10, P11 | `permits.*` | `ohs/permits` | /ohs/permits | `test_f11_permit_rules`, `test_permit_expiry_and_daily` |
| F12 | — | P09 | `reports.kpis` | `ohs/dashboard` | /ohs | `test_r02_kpis` |
| F16 | RG20, RG21 | — | `attachments.*` | `POST ohs/{incidents|hazards|inspections}/{id}/attachments`, `GET/DELETE ohs/attachments/{id}` | fiches incident, risques, inspections | `test_attachments.py` |
| R01 PDF | — | P07 | `pdf.register_pdf` | `GET ohs/hazards/pdf` | /ohs/risks | `test_api_upload_and_pdf` |
| F13 | — | P08 | `scheduled.run_daily` | commande `ohs_daily` | — | `test_permit_expiry_and_daily` |
