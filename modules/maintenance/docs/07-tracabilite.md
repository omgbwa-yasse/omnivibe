# 35 Maintenance — Matrice de traçabilité

| F | Règles | Paramètres | Activités | Service | Endpoint | Écran | Tests |
|---|--------|------------|-----------|---------|----------|-------|-------|
| F01 | — | — | — | `assets.create_site`, `create_location` | `POST sites`, `sites/{id}/locations` | (admin, API) | fixture `plant` |
| F02 | RG01–RG03 | P03 | A15 | `assets.create_equipment`, `update_equipment` | `POST/PATCH equipment` | Équipements | `test_f02_*`, `test_create_equipment_over_api` |
| F03 | RG04, RG05 | — | A16 | `set_equipment_status`, `scrap_equipment`, `move_equipment` | `equipment/{id}/set-status`, `scrap`, `move` | Fiche équipement | `test_f03_*`, `test_scrap_deactivates_plans` |
| F04 | RG04, RG06, RG11 | P10 | A14 | `record_meter_reading` | `equipment/{id}/meters/{m}/readings` | Fiche équipement | `test_f04_*`, `test_f14_rg11_*` |
| F05 | RG10 | — | — | `create_spare_part`, `link_part` | `spare-parts` | (API) | `test_f09_rg10_*` |
| F06 | — | P02, P09 | A01 | `work.create_request` | `POST requests` | Demandes | `test_f06_*`, `test_employee_reports_*` |
| F07 | RG07, RG08 | P01 | A02, A03 | `accept_request`, `reject_request` | `requests/{id}/accept`, `reject` | Demandes | `test_f07_*`, `test_full_corrective_flow_over_api` |
| F08 | RG04 | P01, P08 | A04, A18 | `create_work_order`, `plan_work_order`, `update_work_order` | `POST work-orders`, `plan`, `PATCH` | Nouvel ordre, fiche | `test_f08_*`, `test_p08_*`, `test_status_cannot_be_patched` |
| F09 | RG09, RG10 | P04 | A05–A08 | `start/hold/resume_work_order`, `record_operation`, `add_labor`, `add_part_usage` | `start`, `hold`, `resume`, `operations`, `labor`, `parts` | Fiche ordre | `test_f09_*` |
| F10 | RG09, RG11–RG14 | P05, P06 | A09, A13 | `complete_work_order` | `complete` | Fiche ordre | `test_f10_*` |
| F11 | RG15 | — | A10, A11 | `validate_work_order`, `reopen_work_order` | `validate`, `reopen` | Fiche ordre | `test_f11_*`, `test_forbidden_transition_is_409` |
| F12 | — | — | A17 | `cancel_work_order` | `cancel` | Fiche ordre | `test_f12_*` |
| F13 | — | — | — | (vue) | `task-lists` | (API) | `test_f08_numbering_and_task_list_copied` |
| F14 | RG11 | — | A13 | `save_plan` | `plans` | (API) | `test_f14_*` |
| F15 | RG16 | P07 | A12 | `generate_due_preventive` | `plans/generate` ; commande planifiée | (API) | `test_f15_*` |
| F16 | — | — | — | `selectors.backlog`, `reliability`, `preventive_ratio`, `costs_by_equipment` | `reports/{code}` | Tableau de bord des ordres | `test_reports` |
| T11 | — | — | — | `defaults.install` | `references/install-defaults` | — | `test_defaults_idempotent_*` |
| C01–C04 | — | — | — | `settings.py` | `/configuration/status` (noyau) | — | `test_configuration_checks` |
| Cloisonnement | — | — | — | `selectors.visible_*` | toutes | — | `test_isolation_other_entity_sees_nothing` |

**Écarts restants (version suivante)** : écrans d'administration des sites, plans, gammes et pièces (API prêtes) ;
bon de travail PDF (module 121) ; N04 (retard) et N05 (garantie) ; import Excel des équipements (module 123) ;
outils MCP déclarés au manifeste non encore branchés ; QR code imprimable.
