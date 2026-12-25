# 139 — Cahier de recette

| # | Scénario | Attendu | Test |
|---|---|---|---|
| 1 | `help` sans `use_console` | Erreur de permission | test_rights_are_the_users |
| 2 | `help` | Modules visibles seulement, < 1 500 caractères | test_help_is_progressive_and_short |
| 3 | `ls … -n 3 -f id,body -s -id` | En-tête `# 3 of 30 · next: -o 3`, TSV | test_ls_get_count_hist_compact_output |
| 4 | Canal privé dont on n'est pas membre | 0 résultat | test_rights_are_the_users |
| 5 | P01 = 500 | Sortie coupée | test_budget_cuts_long_output |
| 6 | Champ masqué | `•••` | test_hidden_fields |
| 7 | `new …` puis Confirmer | Aperçu sans ligne, puis création ; autre personne refusée ; double confirmation refusée | test_write_preview_then_confirm |
| 8 | Règle métier violée | Erreur RG du module dès l'aperçu | test_preview_reports_business_rules |
| 9 | `do … archive_channel` | Transition après confirmation | test_transitions_through_do |
| 10 | Politique read / none | Écriture refusée / module invisible | test_policies |
| 11 | Quota | Erreur RG06 | test_quota_and_journal |
| 12 | API console | run, decide, complete | test_console_api |
| 13 | MCP | 401 sans jeton ; tools/list selon portée ; écriture via omni_write ; révocation | test_mcp_gateway |
| 14 | Module 8 | 2 outils en mode compact, catalogue complet sinon | test_assistant_receives_two_compact_tools |
| 15 | Navigateur | `/ai-shell` : saisie, aperçu, confirmation, jeton | **à faire manuellement** |
