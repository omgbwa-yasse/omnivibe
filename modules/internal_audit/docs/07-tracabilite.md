# 118 Audit interne — Traçabilité

| Fonction | Règles | Paramètres | Service | Endpoint | Écran | Tests |
|----------|--------|------------|---------|----------|-------|-------|
| F01 Référentiels | — | P07 | `references.save_type`, `save_area`, `defaults.install` | `GET /internal-audit/references`, `POST /internal-audit/references/{types,areas}` | /internal-audit/settings | `test_defaults_and_checks`, `test_references_rules`, `test_references_plans_and_reports` |
| F02 Plan annuel | RG10 | — | `references.create_plan`, `approve_plan` | `POST /internal-audit/plans`, `…/plans/{id}/approve` | /internal-audit/plan | `test_plans_and_reports` |
| F03 Mission | RG01, RG04 | P01 | `audits.create_audit`, `update_audit` | `POST /internal-audit/audits`, `PATCH …/audits/{id}` | /internal-audit, /internal-audit/{id} | `test_f03_numbering_and_planned_event`, `test_engagement_through_the_api` |
| F04 Équipe | RG02, RG03 | P02 | `audits.set_team` | `…/audits/{id}/team` | /internal-audit/{id} | `test_rg02_rg03_independence` |
| F05 Lancement | — | — | `audits.start_audit` | `…/start` | /internal-audit/{id} | `test_f05_start_copies_the_programme` |
| F06 Programme | RG05, RG11 | — | `fieldwork.add_check`, `record_check` | `…/checks`, `…/checks/{id}/record` | /internal-audit/{id} | `test_working_papers_are_team_only`, `test_rg05_rg06_draft_report` |
| F07 Constats | RG06 | — | `fieldwork.add_finding`, `update_finding` | `…/findings`, `…/findings/{id}/update` | /internal-audit/{id} | `test_rg05_rg06_draft_report` |
| F08 Rapports, réponses | RG07, RG08, RG12 | P03, P05 | `audits.set_opinion`, `draft_report`, `issue_report`, `followup.respond` | `…/opinion`, `…/draft`, `…/issue`, `…/findings/{id}/respond` | /internal-audit/{id} | `test_f08_rg07_rg08_responses_and_issue`, `test_risk_acceptance_needs_no_action` |
| F09 Clôture, annulation | RG09 | P06 | `audits.close_audit`, `cancel_audit` | `…/close`, `…/cancel` | /internal-audit/{id} | `test_f11_rg09_follow_up_and_closing`, `test_cancel_and_forbidden_transitions` |
| F10 Journal | — | — | `audits.note`, `add_note` | `…/notes`, `…/history` | /internal-audit/{id} | `test_engagement_through_the_api` |
| F11 Actions | RG08, RG09 | P06 | `followup.add_action`, `implement_action`, `verify_action` | `…/findings/{id}/actions`, `GET /internal-audit/actions`, `…/actions/{id}/{implement,verify}` | /internal-audit/follow-up, /internal-audit/{id} | `test_f11_rg09_follow_up_and_closing`, `test_engagement_through_the_api` |
| F12 Rappels | — | P04 | `followup.daily` | commande `internal_audit_daily` | — | `test_f12_daily_reminders` |
| F13 Non-conformité | — | — | `fieldwork.raise_nonconformity` → `quality.create_nonconformity` | `…/findings/{id}/nc` | /internal-audit/{id} | `test_f13_nonconformity_in_quality` |
| F14 Rapports | — | P07 | `selectors.report_plan`, `report_findings`, `report_actions`, `report_coverage` ; 6 indicateurs | `GET /internal-audit/reports/{plan,findings,actions,coverage}` | /internal-audit, /internal-audit/plan | `test_plans_and_reports`, `test_references_plans_and_reports` |
| Cloisonnement, RG11 | RG11 | — | `selectors.visible_audits`, `sees_working_papers` | toutes | — | `test_rg11_visibility`, `test_partitioning_and_rights` |
| Langue | — | — | `locale/fr` | — | — | `test_errors_are_translated` |
