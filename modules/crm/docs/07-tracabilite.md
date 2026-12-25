# 142 CRM — Matrice de traçabilité

| Fonctionnalité | Règles | Paramètres | Activités | Service | Endpoint | Écran | Tests |
|----------------|--------|------------|-----------|---------|----------|-------|-------|
| F01 | RG01, RG02 | P01 | A01 | `create_lead`, `validate_lead` | `POST crm/leads` | Pistes | `test_rg01_*`, `test_api_create_lead_*` |
| F02 | RG03 | P04, P05 | A04 | `score_lead`, `rescore` | `POST crm/leads/{id}/rescore` | Pistes | `test_rg03_*` |
| F03 | RG05, RG06 | — | A05, A12 | `find_duplicate`, `merge_leads`, `merge_candidate`, `dismiss_candidate` | `crm/duplicates/{id}/merge-pair`, `/dismiss`, `crm/leads/{id}/merge` | Doublons à vérifier | `test_rg05_*` |
| F04 | RG04 | P03, P06 | A07 | `team_for`, `next_salesperson`, `reassign` | `crm/leads/{id}/reassign` | Pistes, Équipes | `test_rg04_*` |
| F05 | RG06, RG07 | P13 | A13 | `guard_convert`, `effect_convert` | `crm/leads/{id}/qualify`, `/convert`, `/disqualify` | Pistes | `test_rg07_*`, `test_rg06_*`, `test_disqualify_*` |
| F06 | RG09 | — | — | `validate_stage`, `validate_pipeline` | `crm/pipelines`, `crm/stages` | Pipelines, Étapes | `test_contract_and_defaults` |
| F07 | RG09–RG12 | — | B02 | `move_stage` | `crm/opportunities/{id}/move-stage`, `GET crm/board` | `/crm/pipeline` | `test_rg10_*`, `test_rg12_*`, `test_api_board_*` |
| F08 | RG16 | — | — | `prepare_line`, `refresh_amount` | `crm/opportunity-lines` | Produits de l'opportunité | `test_rg14_*` |
| F09 | RG13–RG15 | P08 | B06, B08, B09 | `effect_win`, `guard_lose`, `effect_lose`, `effect_reopen` | `/win`, `/lose`, `/reopen` | Opportunités, kanban | `test_rg13_*`, `test_rg15_*`, `test_close_needs_right` |
| F10 | RG14 | P09, P15 | B07 | `build_quote`, `make_quote` | `/make-quote` | Opportunités | `test_rg14_*` |
| F11 | RG08 | P11, P12 | A03 | `account_for_email`, `remember_domain` | `crm/account-domains` | Domaines des comptes | `test_rg08_*` |
| F12 | RG20 | P07 | C02 | `mark_stalled` | tâche `crm_daily` | Tableau de bord | `test_rg20_*` |
| F13 | RG17 | — | — | `validate_activity`, `effect_done` | `crm/activities`, `/done` | Activités | `test_rg17_*`, `test_f13_*` |
| F14 | — | — | — | `daily` | tâche `crm_daily` | Tableau de bord | `test_contract_and_defaults` |
| F15 | RG18 | — | S02 | `enroll`, `advance`, `effect_stop` | `/enroll`, `crm/enrollments/{id}/stop` | Séquences | `test_rg18_sequence` |
| F16 | RG19 | P14 | A01 | `submit_form`, `embed_code` | `POST crm/capture/<clé>`, `crm/forms/{id}/embed-code` | Formulaires de capture | `test_rg19_*`, `test_embed_code` |
| F17 | — | — | C03 | `refresh_targets` | `crm/targets` | Objectifs | `test_rg14_*` |
| F18 | — | — | — | `funnel`, `forecast`, `win_rate` | `crm/reports/funnel`, `/forecast`, `crm/_dashboard` | `/crm/reports`, `/apps/crm` | `test_api_board_*` |

Transverse : contrat manifeste ↔ code (`test_contract_and_defaults`), événements déclarés (`test_every_emitted_event_is_declared`), cloisonnement (`test_t10_isolation`), valeurs par défaut idempotentes (`assert_defaults_idempotent`).
