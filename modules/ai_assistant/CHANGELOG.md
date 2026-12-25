# Changelog — 8 Assistant IA

Format : [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/), versions [SemVer](https://semver.org/lang/fr/).

## [0.3.0] — 2026-12-23

### Ajouté
- Mentions dans l'assistant : `@` propose les applications installées, `__` les personnes (celles de sa propre organisation d'abord, puis celles des autres entités que l'utilisateur voit déjà). Les mentions apparaissent en pastilles ; une application mentionnée est cliquable.
- Une mention d'application oriente la réponse : une consigne système nomme l'application, et quand les outils sont listés un par un, le modèle ne reçoit que ceux de l'application. Les droits ne changent pas.
- Symboles réglables par entité : P13 (application, `@` par défaut) et P14 (personne, `__` par défaut).
- API `GET /ai/mentions?entity=&kind=apps|people|signs&q=`.

## [0.2.0] — 2026-12-23

### Ajouté
- Mémoire personnelle indexée et classée (`Memory`) : l'IA reçoit seulement la liste des catégories, puis cherche par titre (`mem index|ls|find|get|add|set|forget`).
- Résumé et classement automatiques de chaque conversation à sa clôture ou après inactivité (P10, tâche planifiée `ai_memory`).
- Historique : recherche `?q=`, filtre `?category=`, renommage, clôture ; API « Ma mémoire » (`/ai/memories`).
- Refus des secrets, mots de passe, numéros de carte ou de compte en mémoire.
- Origine des conversations ouvertes par une mention (module 140).

## [0.1.0] — 2026-11-29

Première version, construite avec le skill omni-module-builder (pipeline complet, docs/01 à 07).

### Ajouté
- Conversations et messages (format commun), quatre pilotes : `anthropic`, `openai_compatible` (OpenAI, Mistral, Ollama, vLLM, LM Studio), `gemini`, `http_generic`.
- Fournisseurs, modèles, profils d'usage (conversation, résumé, rédaction, extraction), modèle de secours.
- Boucle d'agent avec outils du noyau (`omni/ai_tools.py`) : lecture immédiate, écriture avec confirmation, action sensible avec confirmation et motif ; 5 étapes au plus.
- Politique : fournisseurs externes interdits par défaut, données personnelles masquées, quotas par utilisateur et par entité, coût suivi par modèle.
- Purge des conversations après 90 jours (`ai_purge`), contrôles C01–C02.
- API `/api/v1/ai/…`, écrans `/assistant` et `/assistant/settings`, traductions.
- Tests : 16 (services 94 %).

### Sécurité
- Aucune clé de fournisseur renvoyée par l'API ; secrets chiffrés au repos.
- Les pilotes sont validés contre un serveur HTTP local simulant chaque protocole ; la validation sur comptes réels reste à faire.
