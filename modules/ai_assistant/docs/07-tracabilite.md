# 8 Assistant IA — traçabilité et contrôle qualité

| F | Règles | Service | Endpoint | Écran | Tests |
|---|--------|---------|----------|-------|-------|
| F01 | — | `save_provider`, `test_provider`, pilotes | `GET/POST ai/providers`, `…/test` | Réglages | `test_admin_*`, `test_*_protocol` (4 protocoles contre un serveur HTTP local) |
| F02 | — | `save_model` | `POST ai/providers/{id}/models` | Réglages | `test_admin_*` |
| F03 | RG06 | `save_profile`, `call_model` | `PUT ai/profiles/{code}` | Réglages | `test_rg06_fallback_model` |
| F04 | — | `start_conversation`, `send_message` | `ai/conversations…` | Assistant | `test_a03_*`, `test_api` |
| F05 | RG01, RG07, RG08 | `_continue`, `_run_tool`, `omni/ai_tools.py` | — | Assistant | `test_a04_*`, `test_a06_*`, `test_rg08_*` |
| F06 | RG02 | `decide_tool` | `POST ai/tool-calls/{id}/decide` | Assistant (Confirmer / Refuser) | `test_a05_*`, `test_a06_*`, `test_api` |
| F07 | RG03, RG04 | `allowed_model`, `mask` | — | — | `test_rg03_*` |
| F08 | RG05 | `check_quotas` | — | — | `test_rg05_quotas` |
| F09 | — | `usage_report` | `GET ai/usage` | Réglages (usage) | `test_admin_*` |
| F10 | — | `run_profile` | `POST ai/run` | — | `test_a07_*` |
| F11 | — | `purge_conversations` | commande `ai_purge` | — | `test_a09_purge` |

Contrôles (29/11/2026) : module 16 tests, services 94 % ; ruff, mypy, migrations, dépendances, tsc, ESLint, Prettier sans erreur.

## Points ouverts

1. **Essai avec un vrai modèle** : aucun fournisseur disponible sur la machine de développement ; les protocoles sont vérifiés contre un serveur qui les imite. À faire : un essai avec Ollama et un avec une clé Anthropic ou OpenAI.
2. Flux de réponse en direct (streaming), export des conversations, alerte de quota à 80 %.
3. Les adresses des fournisseurs ne sont pas filtrées contre les adresses internes : c'est voulu (serveurs locaux) et réservé à l'administrateur.