# 8 Assistant IA — Étape 1 : cadrage

Statut : **à valider** (29/11/2026).

## Récapitulatif

| # | Information | Décision |
|---|-------------|----------|
| 1 | Module | 8 Assistant IA (`ai_assistant`) |
| 2 | Type | Module du noyau (transversal) |
| 3 | Problème et objectifs | Donner à chaque utilisateur un assistant qui **cherche, résume, rédige, saisit et agit** dans Omni avec ses propres droits. Objectifs : 0 action hors droits ; 100 % des appels d'outils journalisés ; coût par client plafonné et mesuré ; fonctionnement **sans aucun fournisseur externe** possible (modèle local) |
| 4 | Utilisateurs | Tout utilisateur (assistant) ; administrateur du module (fournisseurs, quotas, politiques) ; auditeur (journal d'usage) ; agents externes via MCP (add-ons MCP, section 11 du catalogue) |
| 5 | Modules requis | 7 API (outils), 6 Audit. **Configuré** : au moins un fournisseur actif et testé |
| 6 | Add-ons | Facultatifs : `ai_voice` (saisie vocale, transcription), `ai_rag_archives` (recherche sémantique dans l'Archivage, requiert 14), `ai_a2a` (agents à agents, section 12). Les add-ons MCP de chaque module fournissent les outils |
| 7 | Contraintes | Données personnelles (aucune donnée envoyée à un fournisseur non autorisé par l'entité) ; secret professionnel (santé, juridique) ; IA à risque limité (transparence : l'utilisateur sait qu'il parle à une IA) ; pas de décision automatique ayant un effet juridique sans validation humaine |
| 8 | MVP | Fournisseurs multiples (décision 1), routage, conversation avec outils des modules installés, confirmation humaine des actions d'écriture, journal et quotas, filtres de données sortantes, résumé et rédaction. **Hors MVP** : entraînement ou ajustement de modèles, agents autonomes planifiés (A2A), voix |
| 9 | Volumes | 10 à 2 000 requêtes par jour et par entité ; réponses en flux (streaming) |

## Décision structurante (utilisateur, 29/11/2026)

**Tout type de fournisseur, local comme propriétaire.** D'où une couche d'abstraction à **pilotes** :

| Famille de pilote | Exemples couverts | Protocole |
|-------------------|-------------------|-----------|
| Anthropic | Claude (Opus, Sonnet, Haiku) | Messages API |
| Compatible OpenAI | OpenAI, Mistral, Groq, DeepSeek, OpenRouter, Azure OpenAI, **Ollama, vLLM, LM Studio, llama.cpp server** (locaux) | Chat Completions |
| Google | Gemini | Gemini API |
| Générique HTTP | Tout autre service, par gabarit de requête et de réponse | Configurable |

Un pilote est un add-on : ajouter un fournisseur ne modifie pas le module.

## Hypothèses

- H1. Les **capacités** d'un modèle (outils, vision, flux, longueur de contexte, coût par million de jetons) sont déclarées dans sa fiche, pas devinées.
- H2. L'assistant n'a **aucun droit propre** : il agit avec ceux de l'utilisateur, outil par outil, via le moteur de droits.
- H3. Les clés des fournisseurs sont chiffrées (`omni.core.secrets`) et jamais renvoyées par l'API.
- H4. Un modèle local est l'option par défaut recommandée pour les données sensibles.

## Points ouverts

1. Fournisseur proposé par défaut à l'installation : aucun (l'administrateur choisit) ou un modèle local Ollama s'il est détecté.
2. Conservation des conversations : durée par défaut proposée de 90 jours (paramètre).
3. Facturation de l'usage IA dans Omni Cloud : relève du module 124 (compteurs fournis par ce module).