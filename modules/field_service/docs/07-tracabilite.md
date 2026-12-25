# 77 Interventions terrain — Traçabilité

| Fonctionnalité | Règles | Paramètres | Activités | Service | Endpoint | Écran | Tests |
|----------------|--------|------------|-----------|---------|----------|-------|-------|
| F01 Sites | RG10 | — | A13 | `create_site`, `update_site` | `GET/POST /field/sites`, `PATCH /field/sites/{id}`, `GET /field/customer-sites` | /field/sites | `test_resources_validation`, `test_planning_references_sites_reports` |
| F02 Types | — | P05 | A13 | `save_type`, `clean_checklist` | `POST /field/types`, `GET /field/references` | /field/technicians | `test_resources_validation`, `test_defaults_idempotent_and_checks` |
| F03 Techniciens | RG03 | — | A13 | `save_technician` | `POST /field/technicians` | /field/technicians | `test_resources_validation`, `test_planning_references_sites_reports` |
| F04 Demander | RG01 | P01 | A01 | `request_intervention` | `POST /field/interventions` | /field (formulaire) | `test_f04_*`, `test_request_schedule_execute_validate` |
| F05 Planifier | RG02, RG03, RG11 | P02, P03 | A02, A03 | `schedule_intervention` | `POST …/schedule` | /field/{id} | `test_f05_*` |
| F06 Journée | RG09 | P04 | A04, A05 | `start_travel`, `arrive` | `GET /field/my-day`, `POST …/start-travel`, `POST …/arrive` | /field/my | `test_f06_f07_*`, `test_rg09_*` |
| F07 Terminer | RG04, RG05 | — | A07–A09 | `complete_intervention`, `report_digest` | `POST …/complete` | /field/my, /field/{id} | `test_f06_f07_*`, `test_rg04_rg05_*` |
| F08 Visite manquée | RG07 | — | A06 | `fail_visit` | `POST …/fail-visit` | /field/{id} | `test_f08_rg07_failed_visit` |
| F09 Valider | RG06 | — | A10 | `validate_intervention` | `POST …/validate` | /field/{id} | `test_f09_*`, `test_forbidden_transitions` |
| F10 Annuler | — | — | A11 | `cancel_intervention` | `POST …/cancel` | /field/{id} | `test_f10_*` |
| F11 Planning | RG08 | — | — | `selectors.planning` | `GET /field/planning` | /field | `test_f11_*`, `test_planning_references_sites_reports` |
| F12 Relances, rapports | — | P06 | A12 | `remind_late`, `report_*` | `GET /field/reports/{activity,service,times,parts}` | /field (chiffres) | `test_f12_*`, `test_reports_activity`, `test_f09_*` |
| Visibilité | RG08, RG10 | — | — | `visible_interventions`, `sees_personal` | toutes les lectures | toutes | `test_rg08_visibility`, `test_errors_and_isolation` |
| Contrôles C01–C04 | — | — | — | `settings.py` | état de configuration | /settings | `test_defaults_idempotent_and_checks` |

## Événements
| Événement | Émis par | Contenu utile | Consommateur |
|-----------|----------|---------------|--------------|
| field_service.intervention_requested | A01 | id, number, customer_id | — |
| field_service.intervention_scheduled | A02/A03 | recipient_ids (technicien, ancien technicien), start | Notifications N01 |
| field_service.intervention_started | A04 | — | — |
| field_service.intervention_done | A09 | recipient_ids (demandeur, planificateurs) | Notifications N02 |
| field_service.intervention_closed | A10 | billable, lines (main-d'œuvre en h, pièces), travel/work minutes | add-on facturation |
| field_service.intervention_cancelled | A11 | recipient_ids (technicien) | — |
| field_service.visit_failed | A06 | reason, recipient_ids (planificateurs) | Notifications N03 |
| field_service.intervention_late | A12 | recipient_ids (planificateurs) | Notifications N04 |

## Indicateurs (module 37)
`field_service.open_interventions`, `completed`, `first_time_fix`, `on_time`, `avg_work_minutes` — droit `field_service.report`.
