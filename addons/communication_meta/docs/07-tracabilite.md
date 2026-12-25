# communication_meta — Traçabilité

| Fonctionnalité | Règles | Paramètres | Service | Endpoint | Écran | Tests |
|----------------|--------|------------|---------|----------|-------|-------|
| F-M01 | RG-M03, RG-M06, RG-M07 | P03 | `handle`, `verify`, `check_signature` | `GET/POST communication_meta/webhook/<clé>` | — | `test_rgm03_*`, `test_fm01_*`, `test_fm02_*`, `test_messenger_*` |
| F-M02 | RG-M04 | P01, P02 | `guard_window`, `send_outbound` | `POST communication/conversations/{id}/reply` | Boîte de réception | `test_fm02_*`, `test_rgm04_*`, `test_messenger_*` |
| F-M03 | RG-M05 | — | `send_template` | `POST communication_meta/conversations/{id}/template` | Boîte de réception | `test_rgm04_*` |
| F-M04 | RG-M08 | — | `simulate` | `POST accounts/{id}/simulate` | /communication/meta | `test_simulator_*` |
| F-M05 | RG-M01, RG-M02 | — | `save_account`, `test_connection`, `sync_templates` | `accounts`, `accounts/{id}/test|sync` | /communication/meta | `test_rgm01_*`, `test_graph_*`, `test_simulator_*` |
