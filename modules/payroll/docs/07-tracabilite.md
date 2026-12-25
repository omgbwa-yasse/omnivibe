# 32 Paie — Étape 11 : matrice de traçabilité

| F | Règles | Paramètres | Service | Endpoint | Écran | Tests |
|---|--------|------------|---------|----------|-------|-------|
| F01 | RG01–RG04 | — | `references.add_version`, `formula` | `payroll/items`, `items/{id}/versions` | Configuration → Rubriques | `test_rg04_*`, `test_rg03_*`, `test_f01_*`, `test_api_import_and_client_item` |
| F02, F03 | RG05 | — | `references.add_constant_value`, `apply_scale` | `constants/{id}/values` | Configuration → Constantes, Barèmes | `test_f10_computation_of_a_full_month`, `test_rg14_*` |
| F04, F06 | — | P08 | `engine.items_for`, `variables.set_fixed` | `payroll/employees/{id}` | Configuration → Dossier de paie | — (couvert via le calcul) |
| F07 | RG13 | — | `variables.*` | `periods/{id}/variables`, `/import` | Période → Éléments variables | `test_f07_*`, `test_api_import_and_client_item` |
| F08 | RG07 | P06, P07 | `period.sync_inputs`, interfaces 33 / 78 | — | Période (source affichée) | `test_f08_*`, `test_rg07_*` |
| F09 | RG08 | P03 | `period.open_period` | `POST periods` | Période → Ouvrir | `test_rg08_*` |
| F10, F11 | RG06, RG09, RG10 | P04, P14 | `engine.compute`, `period.calculate`, `simulate` | `periods/{id}/calculate`, `/simulate`, `payslips/{id}` | Période, Bulletin | `test_f10_*`, `test_rg06_*` |
| F12 | RG14 | P05, P13 | `period._checks`, `acknowledge` | `anomalies/{id}/acknowledge` | Période → Anomalies | `test_f12_*`, `test_rg14_*` |
| F13 | RG11, RG12, RG13 | P02 | `validate`, `close`, `fingerprint` | `periods/{id}/validate`, `/close` | Période | `test_f13_*` |
| F14 | RG13 | — | `recall.create_recall` | `payroll/recalls` | Rappels | `test_f14_*` |
| F15 | — | — | `handlers.on_exit`, `prepare_final` | évènement `hr.exit_confirmed` | Période (badge solde) | `test_f15_*` |
| F16 | — | P11 | `distribute`, `pdf.payslip_pdf` | `periods/{id}/distribute`, `payslips/{id}?as=pdf` | Mes bulletins, Bulletin | `test_api_rights_privacy_and_pdf` |
| F17, F19 | — | — | `reports.*` | `periods/{id}/reports/{name}` | Rapports | `test_api_rights_privacy_and_pdf` |
| F18 | — | P09 | `declarations.build_all`, `scheduled.run_daily` | `declarations/{id}` | Période → Déclarations | `test_f13_*` |
| F20 | T11 | — | `defaults.install` | `config/defaults` | Configuration | `test_t11_*` |
| F21 | S29 | — | `views.me` | `payroll/me` | Mes bulletins | `test_api_rights_privacy_and_pdf` |

Droits et confidentialité testés : employé limité à ses bulletins clos, administrateur paie sans accès aux montants, autre entité refusée, SoD1, consultation des bulletins journalisée.

Limites connues (0.1.0) : calcul synchrone (P10 non utilisé), mise en page du bulletin fixe, pas d'assistant pas à pas ni de transport YAML, grille salariale sans écran, pas de test Playwright ; voir `03-configuration.md` § 3.13.
