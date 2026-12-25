# 81 Omni Studio — traçabilité et contrôle qualité

| F | Règles | Service | Endpoint | Écran | Tests |
|---|--------|---------|----------|-------|-------|
| F01 | RG02 | `create_module` | `POST studio/modules` | Studio | `test_a01_*`, `test_api` |
| F02 | RG01 | `save_object`, `native_model` | `…/objects` | Concepteur | `test_rg01_*` |
| F03 | RG03, RG04 | `save_field`, `archive_field` | `…/fields` | Concepteur | `test_a03_*` |
| F04 | RG04, RG05 | `save_rule`, `_run_rules` | `…/rules` | Concepteur | `test_a04_*`, `test_rule_runtime_*` |
| F05 | RG06 | `create_record`, `update_record`, `archive_record`, `serialize_record` | `…/records`, `studio/records/{id}` | Application générée | `test_a05_*`, `test_isolation_and_search`, `test_api` |
| F07 | RG07 | `package`, `_sign`, `publisher_key` | `…/package` | Concepteur | `test_a06_*` |
| F08 | RG08 | `submit`, `moderate` | `studio/packages/{id}/action`, `studio/marketplace` | Studio (relecture) | `test_a06_*`, `test_api` |
| F09 | RG07, RG09 | `install`, `verify`, `_apply_definition`, `duplicate` | `studio/install`, `…/duplicate` | Studio (place de marché) | `test_a06_*`, `test_rg07_*` |
| F10 | — | `search_provider`, `register_ai_tools` | `search`, outils IA | — | `test_isolation_and_search`, `test_rule_runtime_*` |
| Expressions | RG04 | `expressions.parse/evaluate` | — | — | `test_expressions_*` (dont 9 tentatives d'exécution de code refusées) |

Contrôles (29/11/2026) : 21 tests, services 91 % ; ruff, mypy, migrations, dépendances, tsc, ESLint, Prettier sans erreur. Essai réel : module « Cimetière municipal », enregistrement DEF-00001 (total calculé 150 000), trouvé par la recherche globale, paquet signé.

## Défaut trouvé et corrigé

Le nom d'accès `objects` donné aux objets d'un module masquait le gestionnaire Django du même nom ; renommé `object_defs`.

## Points ouverts

1. **Place de marché inter-installations** : la publication est locale à l'installation ; le partage entre installations passe par le fichier `.omnipkg.json` signé. Un catalogue central commun reste à héberger.
2. **Affichage des objets d'extension sur les fiches natives** : il faut un point d'extension générique dans l'interface. Les fiches complémentaires se consultent aujourd'hui dans l'application Studio.
3. **Import Excel des objets Studio** (module 123), écrans glisser-déposer, Kanban et calendrier, rapports graphiques.
4. **Tables génériques (JSON)** : des index physiques par champ recherchable seront nécessaires au-delà de quelques centaines de milliers d'enregistrements par objet.