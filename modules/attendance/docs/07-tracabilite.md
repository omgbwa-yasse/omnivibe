# 33 Présences et congés — 07 Matrice de traçabilité

> Réécrite le 21/12/2026 sur le code en place. API montée sous `/api/v1/attendance/`. Écrans sous `/attendance`. Tests : `modules/attendance/tests/test_smoke.py` et `test_flows.py` (25 tests).

| F | Fonctionnalité | Service | Endpoint | Écran | Tests |
|---|----------------|---------|----------|-------|-------|
| F01 | Horaires de travail | `schedule.save_schedule`, `assign_schedule`, `planned` | `GET/POST/PATCH schedules`, `POST employees/{id}/schedule` | Configuration | `test_t11_defaults_idempotent` (horaire STD) |
| F02 | Jours fériés | `schedule.save_holiday`, `delete_holiday`, `generate_holidays` | `holidays`, `POST holidays/generate` | Configuration | `test_f02_*` |
| F03 | Pointer | `punch.punch`, `cancel_punch` | `POST me/punch`, `POST employees/{id}/punches`, `POST punches/{id}/cancel` | Mon temps | `test_f01_punch_and_day` |
| F04 | Calculer les journées | `compute.compute_day`, `compute_range`, `recompute_after` | `GET employees/{id}/days?recompute=true` | Mon temps (mois) | `test_f01_punch_and_day` |
| F05 | Anomalies et corrections | `punch.settle_anomaly` | `GET anomalies`, `POST anomalies/{id}/settle` | À traiter | `test_f17_close_refused_with_open_anomaly` |
| F06 | Types d'absence | vues de référence (RG06 dans `_reference_viewset`) | `absence-types` | Configuration (création, archivage) | `test_f06_rg06_used_type_behaviour_locked`, `test_f01_f06_create_schedule_and_type` |
| F07 | Règles d'acquisition | `balance.rule_days`, `accrue_month` | `accrual-rules` | Configuration | `test_f07_monthly_accrual_idempotent` |
| F08 | Soldes | `balance.figures`, `adjust`, `approve_adjustment` (SoD3) | `GET/POST employees/{id}/balances`, `adjustments`, `POST adjustments/{id}/approve` | Mon temps, À traiter | `test_sod3_big_adjustment_needs_second_person` |
| F09 | Demander une absence | `leave.create_request`, `days_due`, `_check` (RG20–RG24) | `POST requests`, `GET requests/preview` | Mon temps | `test_f09_leave_two_levels_and_balance`, `test_rg_overlap_and_insufficient_balance`, `test_api_leave_flow` |
| F10 | Approuver ou refuser | `leave.approve`, `reject`, `needs_hr`, `can_approve` | `POST requests/{id}/approve`, `reject` | À traiter | `test_f09_*`, `test_api_leave_flow` |
| F11 | Annuler ou modifier | `leave.cancel`, `shorten`, `update_request` | `POST requests/{id}/cancel` / `shorten` | Mon temps, À traiter | `test_f09_*` (restitution du solde) |
| F12 | Justificatifs | `leave.attach`, `can_read_reason` | `POST requests/{id}/attach`, `GET requests/{id}/attachment` | Mon temps (joindre, télécharger) | `test_confidential_reason_masked`, `test_f12_attachment_checked_on_content` |
| F13 | Déléguer l'approbation | `leave.delegate` | `GET/POST delegations` | À traiter | `test_f13_delegate_can_approve` |
| F14 | Heures supplémentaires | `compute` (découpage), `overtime.decide`, `weekly_warning` | `GET overtime`, `POST overtime/{id}/decide` | À traiter | `test_f14_overtime_decisions_and_sod` |
| F15 | Banque d'heures (P20) | `overtime.decide(decision="bank")` | idem | À traiter | `test_f15_bank_refused_when_disabled` |
| F16 | Feuille de temps | `period.timesheet`, `validate_timesheet` | `GET periods/{id}/timesheets`, `POST timesheets/{id}/validate` | Périodes | `test_f16_timesheet_validation` |
| F17 | Périodes et régularisations | `period.close_period`, `reopen_period`, `regularize` | `POST periods/{id}/close` / `reopen`, `POST employees/{id}/regularize` | Périodes | `test_f17_close_refused_with_open_anomaly` |
| F18 | Absences collectives | `leave.collective` | `POST collective` | À traiter | `test_f18_collective_reports_failures_without_blocking` |
| F19 | Calendrier d'équipe | `reports.team_calendar` | `GET team` | Équipe | — |
| F20 | Import et export | `interop.to_ics`, `interop.import_punches`, `interop.import_balances` (simulation) ; CSV dans la vue `export` | `GET export` (`as=ics`), `POST import/punches`, `POST import/balances` | Rapports (CSV, iCalendar), Configuration (import) | `test_f20_*` |
| F21 | Rapports | `services/reports.py` (R01–R10) | `GET reports/{name}` | Rapports | — |
| F22 | Réactions aux événements RH | `handlers.on_suspension`, `on_exit` | bus d'événements | — | — |
| F23 | Valeurs par défaut et tâches | `defaults.install`, `scheduled.run_daily`, `run_monthly` | `POST config/defaults` ; commandes `attendance_daily`, `attendance_monthly`, `attendance_defaults` | Configuration | `test_t11_defaults_idempotent` |
| F24 | Libre-service | vue `me` | `GET me` | Mon temps | `test_api_me_and_isolation` |

## Écarts connus

- Valeurs légales du pack Cameroun marquées VERIFY : à faire confirmer par un juriste.
- Pas de tests de navigateur (Playwright) ; les écrans sont vérifiés par TypeScript et ESLint.
