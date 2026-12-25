# 8 Assistant IA

Assistant qui cherche, résume, rédige et agit dans Omni **avec les droits de l'utilisateur**, sur **tout fournisseur** : local (Ollama, vLLM, LM Studio, llama.cpp) ou propriétaire (Anthropic, OpenAI, Mistral, Gemini, OpenRouter…).

- **Pilotes** (`drivers/`) : `anthropic`, `openai_compatible`, `gemini`, `http_generic`. Un nouveau protocole = une classe `Driver` enregistrée (add-on possible).
- **Outils** : registre du noyau `omni/ai_tools.py`. Chaque module déclare les siens (`ai_tools.py`) : `search`, `my_tasks`, `create_task`, `my_events`, `my_notifications` livrés. Lecture exécutée aussitôt ; écriture soumise à confirmation.
- **Sécurité** : fournisseurs externes interdits par défaut (P01), données personnelles masquées (P02), quotas (P04, P05), journal de chaque appel d'outil, clés chiffrées.
- **Écrans** : Assistant (`/assistant`), Réglages (`/assistant/settings`), politique et quotas dans Configuration.

Documentation : [docs/](docs/02-fonctionnalites.md).