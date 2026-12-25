# 8 Assistant IA — Étape 2 : spécification fonctionnelle

Statut : **livré** (29/11/2026). Cadrage et référentiel : `01-cadrage.md`, `01b-referentiel.md`.

## 2.1 Arbre des fonctionnalités

| Code | Fonctionnalité | MoSCoW | Cible |
|------|----------------|--------|-------|
| F01 | Fournisseurs (pilotes Anthropic, compatible OpenAI dont Ollama / vLLM / LM Studio, Gemini, HTTP générique) | Doit | MVP |
| F02 | Modèles et capacités (outils, prix par million de jetons, devise) | Doit | MVP |
| F03 | Profils d'usage (conversation, résumé, rédaction, extraction) avec modèle de secours | Doit | MVP |
| F04 | Conversation | Doit | MVP |
| F05 | Outils des modules, droits de l'utilisateur | Doit | MVP |
| F06 | Confirmation humaine des écritures, motif pour les actions sensibles | Doit | MVP |
| F07 | Politique de données (externe interdit par défaut, masquage) | Doit | MVP |
| F08 | Quotas (jetons par utilisateur, coût par entité) | Doit | MVP |
| F09 | Usage et coûts (R01) | Doit | MVP |
| F10 | Usage ponctuel : résumer, rédiger, extraire | Devrait | MVP (API) |
| F11 | Purge des conversations | Doit | MVP |
| F12 | Flux de réponse en direct (streaming) | Devrait | Version suivante |
| F13 | Recherche sémantique (RAG), voix, agents A2A | Pourrait | Add-ons |

## 2.2 Grille standard (objets Conversation, AiProvider)

| # | Décision |
|---|----------|
| S01 Création | Conversation : un clic ; fournisseur : nom, protocole, adresse, clé, local |
| S02 Modification | Fournisseur et modèles par l'administrateur ; messages non modifiables |
| S05 Suppression | Conversation : par son auteur ; purge après P03 jours |
| S09 Recherche | Non (conversations privées) |
| S12 Export | Version suivante (export JSON des conversations pour une demande d'accès) |
| S15 Historique | Journal : chaque appel d'outil, chaque décision, chaque changement de fournisseur, modèle ou profil |
| S17 Notifications | Aucune au MVP |
| S22 Multi-entité | Fournisseurs, profils et quotas par entité ; conversations par utilisateur et entité |
| S27 API | `/api/v1/ai/…` |
| S28 MCP | Le registre `omni/ai_tools.py` sert aussi les passerelles MCP |
| S29 Données personnelles | Masquage vers l'externe (P02), purge (P03), contenu marqué sensible |
| S42 Quotas | P04, P05 |

## 2.3 Fiches principales

### F05 / F06 — Outils et confirmation
- **Déroulement** : la question part au modèle avec la liste des outils. Les outils de **lecture** s'exécutent aussitôt avec les droits de l'utilisateur ; leur résultat retourne au modèle. Un outil d'**écriture** crée une action « en attente » : l'utilisateur voit l'outil et ses arguments, puis **Confirme** ou **Refuse**. Après la décision, le modèle reprend.
- **Exceptions** : refus du module (droit absent, validation) → l'appel est « échoué » et le modèle en est informé ; une nouvelle question est refusée tant qu'une action attend.
- **Critères d'acceptation** :
  - Étant donné un outil d'écriture demandé, quand l'utilisateur n'a pas confirmé, alors rien n'est créé.
  - Étant donné un utilisateur sans droit sur les tâches, quand il confirme `create_task`, alors aucune tâche n'est créée et l'appel est « échoué ».

### F07 — Politique de données
- Un fournisseur non local n'est utilisable que si P01 est activé ; sinon la question est refusée avec un message clair.
- Vers un fournisseur externe, courriels et numéros de téléphone sont remplacés (P02).
- **Critère** : étant donné P01 désactivé et un seul modèle externe, quand l'utilisateur pose une question, alors elle est refusée (409).

### F03 — Routage et secours
- Le profil désigne un modèle et un modèle de secours ; une erreur du premier bascule sur le second ; chaque tentative est enregistrée (`UsageRecord.ok`).

## 2.4 Règles de gestion

| Code | Règle | Paramètre |
|------|-------|-----------|
| RG01 | L'assistant agit avec les droits de l'utilisateur, outil par outil | — |
| RG02 | Écriture = confirmation ; sensible = confirmation + motif | — |
| RG03 | Aucun fournisseur externe sans autorisation | P01 |
| RG04 | Données personnelles masquées vers l'externe | P02 |
| RG05 | Jetons par utilisateur et coût par entité plafonnés par mois | P04, P05 |
| RG06 | Bascule sur le modèle de secours en cas d'erreur | — |
| RG07 | Le contenu renvoyé par les outils est une donnée, jamais une instruction (consigne système livrée) | modèle `ai_system_prompt` |
| RG08 | Au plus P06 appels d'outils enchaînés par question | P06 |

## 2.5 Notifications

Aucune au MVP (alerte de quota à 80 % : version suivante).

## 2.6 Rapports

| Code | Rapport | Mesure |
|------|---------|--------|
| R01 | Usage et coûts | Appels, erreurs, jetons et coût par modèle et par utilisateur sur une période |

## 2.7 Droits par défaut

| Action | Tous les postes | Secrétaire général |
|--------|-----------------|--------------------|
| `ai_assistant.use` | ✓ | ✓ |
| `ai_assistant.view_usage` | — | ✓ |
| `ai_assistant.admin` | — | ✓ |