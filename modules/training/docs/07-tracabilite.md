# 129 Formation et compétences — Étape 11 : matrice de traçabilité

| F | Règles | Paramètres | Service | Endpoint | Écran | Tests |
|---|--------|------------|---------|----------|-------|-------|
| F01 | RG01, RG02 | — | `models`, `guards` | `training/skills` | Compétences → Référentiel | `test_t6_*`, `test_f05_*` |
| F02 | — | — | `skills.import_skills` | `skills/import` | Compétences | `test_f24_history_and_f02_*`, `test_api_*` |
| F03 | — | — | `skills.set_requirement` | `training/jobs` | Compétences → Profils | `test_f04_*` |
| F04 | RG05, RG06 | — | `skills.gaps`, `matrix`, `needs_from_gaps` | `skills/matrix`, `skills/needs-from-gaps` | Compétences → Matrice | `test_f04_*` |
| F05 | RG03, RG04 | P04 | `skills.assess`, `decide`, `propose_from_training` | `assessments` | Compétences → Fiche salarié | `test_f05_*`, `test_p04_*` |
| F06–F07 | RG01 | P11 | vues | `courses`, `providers`, `trainers` | Catalogue | `test_api_*` |
| F08 | RG07, RG08 | — | `qualifications.grant`, `revoke` | `qualifications` | Habilitations | `test_f09_*`, `test_f15_*` |
| F09 | RG06 | P13 | `qualifications.run` | tâche `training_daily` | Habilitations | `test_f09_*` |
| F10 | RG08, D2 | — | `interface` ; `shifts.rules` RG11 | — | Planning (78) | `test_f09_*`, `test_d2_*` |
| F11 | RG06 | P05 | `needs.request_need`, `decide_need` | `needs` | Mon espace, Besoins et plan | `test_f11_*` |
| F12 | RG11 | — | `needs.create_plan`, `add_line`, `plan_action`, `copy_plan` | `plans` | Besoins et plan | `test_f12_*` |
| F13–F14 | RG09, RG10, RG12 | P06, P07, P15 | `sessions.create_session`, `enroll`, `withdraw`, `session_action` | `sessions`, `enroll`, `enrollments/*` | Sessions | `test_f14_*`, `test_p04_*` |
| F15 | RG13, RG14 | P03 | `sessions.mark_attendance`, `close_session` | `attendance`, `close` | Sessions | `test_f15_*`, `test_api_*` |
| F16 | — | — | `sessions.add_cost` | `costs` | Sessions | — (couvert par R06 en API) |
| F17–F18 | RG15 | P08–P10 | `evaluations.submit` | `evaluations/{id}` | Évaluation | `test_f17_*`, `test_daily_*` |
| F19 | RG16 | P02 | `sessions._certificate`, `pdf` | `certificates/{id}` | Mon espace, Sessions | `test_f15_*`, `test_api_*` |
| F20 | — | — | `development.*` | `development` | Besoins et plan, fiche salarié | — |
| F21 | — | P11 | `views.me` | `training/me` | Mon espace | `test_api_*` |
| F22 | — | P08 | `reports.*` | `reports/{name}` | Rapports | `test_api_*` |
| F23 | T11 | — | `defaults.install` | `config/defaults` | Configuration | `test_t11_*` |
| F24 | — | — | `history.import_history` | `training/history` | Configuration | `test_f24_*` |
| RG17 | — | — | `handlers.on_exit` | évènement `hr.exit_confirmed` | — | `test_rg17_*` |

Tests : 16 dans `tests/test_training.py`. Non couverts par un test dédié : coûts (F16) et plans de développement (F20) — services simples, à compléter ; aucun test Playwright.
