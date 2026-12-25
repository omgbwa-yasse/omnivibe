# 136 Archives historiques — Matrice de traçabilité

| Fonctionnalité | Règles | Paramètres | Service / route | Écran (/apps/historical_archives) | Tests (`tests/test_historical_archives.py`) |
|----------------|--------|------------|-----------------|-----------------------------------|---------------------------------------------|
| F01 Décrire | RG01–RG03 | P08–P10 | `validate_unit`, `compute_open_on` | Unités de description | `test_rg01_*`, `test_rg02_*`, `test_rg03_*` |
| F02 Producteurs | — | — | ressource `creators`, `eac/{id}` | Producteurs, Relations | `test_dublin_core_and_eac` |
| F03 Valider, publier | RG04, RG05 | — | `unit_flow` | Unités (actions) | `test_rg04_*`, `test_rg05_*`, `test_withdraw_cascades_to_children` |
| F04 Entrées | RG07, RG08 | P01, P13 | `accession_flow` | Registre des entrées | `test_rg07_*`, `test_accession_numbering_via_api` |
| F05 Versements | RG09–RG12 | P02, P12, P14, P15 | `slip_flow` | Bordereaux, Lignes | `test_rg09_*`, `test_rg11_*`, `test_rg12_*`, `test_refuse_*`, `test_fetcher_extension_point` |
| F06 Versement depuis 14 | RG10 | P30–P32 | add-on `propose`, `fetch`, handlers | Bordereaux (origine « Archives courantes ») | `addons/historical_archives_transfer/tests/test_transfer.py` (6 tests) |
| F07–F09 Magasins, contenants | RG13 | P11 | `validate_container`, `move_container` | Bâtiments, Salles, Rayonnages, Contenants | `test_rg13_shelf_capacity`, `test_cart_add_and_move` |
| F10–F11 Supports, extraction | RG15 | — | `validate_carrier`, `extraction_failed`, `files/upload` | Supports | `test_rg15_*`, `test_extraction_failed_then_unreadable` |
| F12 Fichiers | RG17 | P18 | `add_digital_object`, `files/{id}/content` | Fichiers numériques | `test_rg17_*`, `test_upload_and_download_api` |
| F13 Intégrité | RG18 | P20 | `verify_fixity`, `daily` | Fichiers (action verify), Contrôles | `test_rg18_fixity`, `test_daily_task` |
| F14 Migration | RG19 | — | `preservation_flow` | Migrations et préservation | `test_rg19_preservation_migration` |
| F15 Risques | RG16 | P25 | `risk_reasons`, `carriers_at_risk` | Tableau de bord, R02 | `test_rg16_risk_reasons`, `test_reports_api` |
| F16 Conservation | RG20, RG21 | — | `validate_report`, `treatment_flow` | Constats d'état, Traitements | `test_rg20_rg21_condition_and_treatment` |
| F17 Climat | RG14 | P16, P17 | `validate_reading` | Relevés climatiques | `test_rg14_environment_alert` |
| F18–F19 Salle de lecture | RG22, RG23 | P03, P07, P22–P24 | `validate_request`, `request_flow` | Lecteurs, Communications | `test_rg22_*`, `test_rg23_*`, `test_reading_cycle_moves_carrier`, `test_reading_requires_permission` |
| F20 Chariots | RG13 | — | `cart_add`, `cart_move`, `cart_clear` | Chariots | `test_cart_add_and_move` |
| F21 Reproductions | RG24 | P04 | `validate_reproduction` | Reproductions | `test_rg24_reproduction` |
| F22 Prêts | RG25 | P05, P26 | `loan_flow` | Prêts, Supports prêtés | `test_rg25_loan_cycle` |
| F23 Éliminations | RG26 | P06, P19 | `weeding_flow` | Éliminations | `test_rg26_weeding_needs_visa` |
| F24 Interopérabilité | RG27 | — | `interop.*`, routes `ead`, `eac`, `dublin-core` | — | `test_rg27_*`, `test_dublin_core_and_eac` |
| F25 Indexation | RG06 | — | `add_terms` | Thésaurus, Indexation | `test_finding_aid_and_terms` |
| F26 Pilotage | — | — | `dashboard.py`, `reports/*` | Tableau de bord | `test_contract` (indicateurs), `test_reports_api` |
| Transverse | T6, T10, T11 | — | kit vertical, `defaults.py` | — | `test_contract`, `test_defaults_*`, `test_isolation`, `test_status_not_writable_and_no_delete`, `test_configuration_checks` |
