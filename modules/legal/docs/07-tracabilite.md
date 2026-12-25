# 117 Affaires juridiques — Traçabilité

| Fonctionnalité | Règles | Paramètres | Service | Endpoint | Écran | Tests |
|----------------|--------|------------|---------|----------|-------|-------|
| F01 Référentiels | — | — | `defaults.install`, `references.save_type/save_jurisdiction/save_rule` | `GET /legal/references`, `POST /legal/references/{kind}` | /legal, /legal/settings | `test_defaults_and_checks`, `test_references_agenda_reports`, `test_reference_rules`, `test_reference_api` |
| F02 Ouvrir | RG01, RG04, RG09 | P01, P06, P07 | `open_matter` | `POST /legal/matters` | /legal | `test_f02_*`, `test_open_and_work_a_litigation` |
| F03 Conseil | RG07 | P02 | `request_advice`, `assign_matter`, `close_matter` | `POST /legal/matters/advice`, `…/assign`, `…/close` | /legal, /legal/{id} | `test_f03_*`, `test_assign_requires_a_handler`, `test_advice_masking_and_isolation` |
| F04 Parties, équipe | RG02 | — | `add_party`, `remove_party`, `set_members` | `…/parties`, `…/parties/{id}/remove`, `…/members` | /legal/{id} | `test_parties_costs_and_reports`, `test_rg02_*` |
| F05 Audiences | RG05 | P05 | `add_hearing`, `hold_hearing`, `postpone_hearing`, `cancel_hearing` | `…/hearings`, `…/hearings/{id}/{hold,postpone,cancel}` | /legal/{id} | `test_f05_*` |
| F06 Délais | — | P03 | `add_deadline`, `references.compute_due`, `complete_deadline`, `drop_deadline` | `…/deadlines`, `…/deadlines/{id}/{done,drop}`, `GET /legal/due-date` | /legal/{id}, /legal/agenda | `test_f12_*`, `test_open_and_work_a_litigation`, `test_calendar_days_*`, `test_working_days_*`, `test_holidays_*`, `test_deadline_from_rule` |
| F07 Frais | RG09 | — | `add_cost`, `mark_cost_paid` | `…/costs`, `…/costs/{id}/paid` | /legal/{id} | `test_parties_costs_and_reports` |
| F08 Risque, provision | RG04 | P06, P07 | `update_matter` | `PATCH /legal/matters/{id}` | /legal/{id} | `test_rg04_*` |
| F09 Journal | — | — | `note`, `add_note` | `…/notes` | /legal/{id} | `test_advice_masking_and_isolation` |
| F10 Fin de vie | RG06, RG07, RG08 | P04 | `close_matter`, `suspend_matter`, `resume_matter`, `reopen_matter`, `cancel_matter` | `…/close`, `…/suspend`, `…/resume`, `…/reopen`, `…/cancel` | /legal/{id} | `test_rg06_*`, `test_suspend_resume_cancel` |
| F11 Agenda | RG03 | — | `selectors.agenda` | `GET /legal/agenda` | /legal/agenda | `test_references_agenda_reports` |
| F12 Rappels, rapports | — | P03, P05, P07 | `procedure.daily`, `report_*` | `GET /legal/reports/{portfolio,exposure,costs,agenda,outcomes}` | /legal (chiffres) | `test_f12_*`, `test_parties_costs_and_reports` |
| Visibilité | RG02, RG03 | — | `visible_matters`, `sees_inside` | toutes les lectures | toutes | `test_rg02_*`, `test_advice_masking_and_isolation` |

## Événements
| Événement | Contenu utile | Consommateur |
|-----------|---------------|--------------|
| legal.advice_requested | recipient_ids (responsables juridiques) | Notifications N01 |
| legal.matter_opened | id, number, kind | — |
| legal.matter_assigned | recipient_ids (juriste) | Notifications N02 |
| legal.provision_changed | risk, provision, previous, currency | add-on `legal_accounting` |
| legal.matter_closed | outcome, recipient_ids (demandeur) | Notifications N03 |
| legal.matter_reopened | — | — |
| legal.hearing_reminder | starts_at, recipient_ids | Notifications N04 |
| legal.deadline_reminder / legal.deadline_overdue | due_on, recipient_ids | Notifications N05 / N06 |
| legal.review_due | recipient_ids (responsable) | Notifications N07 |

Les titres de notification ne contiennent jamais de montant ni de note.

## Indicateurs (module 37)
`legal.open_matters`, `exposure`, `provisions`, `overdue_deadlines`, `costs`, `success_rate` — droit `legal.report`.
