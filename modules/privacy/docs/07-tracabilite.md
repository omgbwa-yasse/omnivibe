# 07 — Matrice de traçabilité (module 125)

| Fonctionnalité | Règles | Paramètres | Service | Endpoint | Écran | Tests |
|----------------|--------|------------|---------|----------|-------|-------|
| F01 Catégories | — | — | `registry.save_category`, `defaults.install` | `POST /privacy/categories`, `GET /privacy/references` | `/privacy/settings` | `test_defaults_and_checks`, `test_references_and_rights` |
| F02 Registre | RG02, RG04, RG05 | P10 | `create_processing`, `update_processing`, `activate_processing`, `retire_processing` | `GET/POST /privacy/processings`, `PATCH /privacy/processings/{id}`, `POST …/{activate,retire}` | `/privacy`, `/privacy/processings/{id}` | `test_f02_record_and_activation_rules`, `test_processing_flow` |
| F03 Revue | RG13 | P06 | `review_processing`, `followup.daily` | `POST …/review` | fiche traitement | `test_f11_daily_and_f12_purge` |
| F04 AIPD | RG03, RG12 | — | `save_dpia`, `submit_dpia`, `review_dpia` | `POST …/{dpia,dpia-submit,dpia-review}` | fiche traitement | `test_rg03_rg12_impact_assessment` |
| F05 Demande | RG01, RG06 | P01, P03 | `requests.create_request` | `POST /privacy/requests` | `/privacy/requests` | `test_f05_f08_request_lifecycle` |
| F06 Identité, attribution, prolongation | RG06, RG09 | P04 | `verify_identity`, `assign_request`, `extend_request` | `POST /privacy/requests/{id}/{verify,assign,extend}` | `/privacy/requests/{id}` | `test_f05_f08_request_lifecycle`, `test_request_flow_and_masking` |
| F07 Recherche des données | — | — | `discovery.find` (point d'extension `personal_data_finders`) | `GET /privacy/requests/{id}/find` | fiche demande | `test_f07_discovery` |
| F08 Réponse, refus, clôture | RG07, RG08 | — | `answer_request`, `reject_request`, `close_request` | `POST …/{answer,reject,close}` | fiche demande | `test_objection_without_identity_and_rejection`, `test_french_message` |
| F09 Signalement | RG01, RG10 | P02, P05 | `breaches.declare_breach` | `POST /privacy/breaches` | `/privacy/breaches` | `test_f09_f10_breach`, `test_breach_declared_by_employee` |
| F10 Évaluation, notifications, clôture | RG10, RG11 | P05, P08 | `assess_breach`, `notify_authority`, `notify_subjects`, `close_breach` | `POST /privacy/breaches/{id}/{assess,authority,subjects,close}` | `/privacy/breaches/{id}` | `test_f09_f10_breach`, `test_breach_without_risk_closes_without_notification` |
| F11 Rappels | — | P07 | `followup.daily` (commande `privacy_daily`) | — | notifications | `test_f11_daily_and_f12_purge` |
| F12 Effacement | RG14 | P09 | `requests.purge` | — | — | `test_f11_daily_and_f12_purge` |
| F13 Rapports | — | — | `selectors.report_*`, `indicators.py` | `GET /privacy/reports/{registry,requests,breaches}` | `/privacy/settings` | `test_reports`, `test_processing_flow` |
| Cloisonnement, masquage | RG14 | — | `selectors.visible_*` | toutes | — | `test_visibility`, `test_request_flow_and_masking` |

Contrôles de configuration : C01 `has_dpo`, C02 `patterns_valid`, C03 `has_categories`, C04 `has_processing` (`test_defaults_and_checks`).
