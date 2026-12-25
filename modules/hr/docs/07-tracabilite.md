# 31 Dossiers RH — Matrice de traçabilité

| F | Règles | Paramètres | Service | Endpoint | Tests |
|---|--------|------------|---------|----------|-------|
| F01 Référentiels | RG01–RG03 | P20 | `services/reference.py` | `/hr/config/<liste>` | `test_t6_*`, `test_t11_*` |
| F02 Grilles | RG10 | P21, P22 | `add_pay_grade`, `grade_on` | `/hr/config/pay-grades` | `test_*grade*` |
| F03 Créer un employé | RG04–RG07 | P01, P23, P30 | `create_employee` | `POST /hr/employees` | `test_f03_*` |
| F04 Personnes à charge | RG08, RG09 | P24–P26 | `save_dependent` | `/employees/{id}/dependents` | `test_*dependent*` |
| F05 Données sensibles | RG26 | — | `log_sensitive_view` | `GET /employees` | `test_list_and_sensitive_masking` |
| F06 Contrat | RG10–RG14 | P02, P22, P27 | `create/sign/activate_contract` | `/hr/contracts` | `test_f06_*` |
| F07 Avenants | RG15, SoD1 | P10 | `*_amendment` | `/hr/amendments` | `test_f07_*` |
| F08 Suspensions | RG22 | — | `suspend`, `resume` | `/contracts/{id}/suspend` | `test_*suspen*` |
| F09 Essai | RG12 | P05, P06 | `confirm/renew_probation` | `/contracts/{id}/confirm-probation` | `test_*probation*` |
| F10 Check-lists | — | P08, P09 | `start_checklist`, `check_item` | `/checklist-items/{id}/check` | `test_*checklist*` |
| F11 Mouvements | RG16–RG18 | P11 | `*_movement` | `/hr/movements` | `test_f11_*` |
| F12 Échelons | RG19 | — | `propose_steps` | — | `test_*step*` |
| F13 Intérim | — | — | `start/end_acting` | `/employees/{id}/acting` | `test_*acting*` |
| F14 Sortie | RG21–RG23, SoD2 | P13 | `*_exit` | `/hr/exits` | `test_f14_*` |
| F16 Documents | RG24, RG25 | P04, P12, P14, P29 | `add_document` | `/employees/{id}/documents` | `test_f16_*` |
| F18–F20 Rapports, registre, DSMO | — | P19, P28, P18 | `reports.py` | `/hr/reports/<nom>`, `/hr/register` | `test_career_reports.py` |
| F21 Données personnelles | RG27 | P17 | `personal_data_export`, `anonymize` | `/employees/{id}/personal-data` | `test_*anonym*` |
| F22 Tâches planifiées | — | P03–P06, P16 | `scheduled.py` | commandes `hr_*` | `test_f06_future_contract_*` |
| F23 Import / export | — | — | `importer.py`, `interop.py` | `/hr/export` | `test_*import*` |

**Non implémenté** : RG30 (quota d'employés du forfait), faute d'API de quota dans le noyau.
