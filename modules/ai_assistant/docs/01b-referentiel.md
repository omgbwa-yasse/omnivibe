# 8 Assistant IA — Étape 1b : référentiel, normes et sous-domaines

Statut : **à valider**.

## 1b.1 Normes et référentiels

| Norme / référentiel | Élément | Couverture | Champ, fonction ou exclusion |
|---------------------|---------|------------|------------------------------|
| Model Context Protocol (MCP) | Outils (nom, description, schéma JSON des arguments) | Oui | `ToolDefinition`, passerelle MCP (catalogue § 11) |
| MCP | Ressources, invites | Partiel | Invites : `PromptTemplate` ; ressources : version suivante |
| JSON Schema | Arguments des outils, sorties structurées | Oui | Validation de chaque appel d'outil avant exécution |
| API Chat Completions (de fait) | Messages, outils, flux SSE | Oui | Pilote « Compatible OpenAI » (couvre les serveurs locaux) |
| Anthropic Messages API | Messages, outils, flux | Oui | Pilote « Anthropic » |
| OWASP Top 10 for LLM Applications | Injection d'invite, divulgation de données sensibles, actions excessives, consommation non bornée… | Oui | SD07 Garde-fous, SD08 Quotas, confirmation humaine (RG) |
| ISO/IEC 42001 (système de management de l'IA) | Inventaire des systèmes d'IA, évaluation des risques, journalisation, supervision humaine | Partiel | Registre des fournisseurs et modèles, journal, politiques ; la certification relève de l'organisation |
| Règlement européen sur l'IA (AI Act) | Transparence (l'utilisateur sait qu'il interagit avec une IA), supervision humaine | Oui | Mention visible, contenu généré marqué, validation humaine des actions |
| Lois sur les données personnelles (RGPD, lois nationales) | Minimisation, transfert vers des sous-traitants, droit d'accès | Oui | SD06 Politique de données, filtres sortants, export des conversations (module 125) |

## 1b.2 Logiciels de référence

| Fonction |   (IA) | Microsoft Copilot / Dynamics | Open WebUI | Décision Omni |
|----------|-----------|------------------------------|------------|---------------|
| Plusieurs fournisseurs | Limité | Non (Azure) | Oui | **Retenue, élargie** (pilotes) |
| Modèles locaux | Non | Non | Oui (Ollama) | **Retenue** |
| Actions dans l'ERP avec droits de l'utilisateur | Partiel | Oui | Non | **Retenue** (outils MCP + moteur de droits) |
| Confirmation avant écriture | Partiel | Oui | — | **Retenue, obligatoire** |
| Quotas et coûts par client | Non | Licence | Non | **Retenue** (multi-tenant) |
| Base de connaissances (RAG) | Partiel | Oui | Oui | Add-on `ai_rag_archives` |

## 1b.3 Glossaire

| Terme | Définition | Nom technique |
|-------|------------|---------------|
| Fournisseur | Service qui exécute des modèles (local ou distant) | `AiProvider` |
| Pilote | Code qui parle le protocole d'une famille de fournisseurs | `driver` |
| Modèle | Modèle précis d'un fournisseur avec ses capacités et coûts | `AiModel` |
| Profil d'usage | Tâche type (conversation, résumé, rédaction, extraction, embedding) liée à un modèle | `UsageProfile` |
| Route | Règle qui choisit le modèle selon l'usage, l'entité, la sensibilité, avec repli | `RoutingRule` |
| Conversation | Fil de messages d'un utilisateur | `Conversation`, `Message` |
| Outil | Fonction d'un module appelable par le modèle | `ToolDefinition` |
| Appel d'outil | Exécution demandée par le modèle, avec arguments et résultat | `ToolCall` |
| Confirmation | Validation humaine d'un appel d'outil d'écriture ou sensible | `ToolCall.confirmation` |
| Invite (prompt) | Modèle de texte système ou utilisateur, versionné | `PromptTemplate` |
| Politique de données | Ce qui peut être envoyé à quel fournisseur | `DataPolicy` |
| Quota | Limite de jetons, requêtes ou coût par période | `UsageQuota` |
| Relevé d'usage | Jetons, durée, coût d'un appel au modèle | `UsageRecord` |

## 1b.4 Liste de profondeur

| # | Dimension | Couverture |
|---|-----------|------------|
| D01 | Référentiels | Catalogue des pilotes, modèles, profils d'usage, invites livrées (SD01, SD02, SD05) |
| D02 | Types configurables | Profils d'usage (T1) : modèle, température, longueur max, outils autorisés |
| D03 | Métadonnées | Exclue : pas de métadonnées métier variables |
| D04 | Entrée | Messages saisis, pièces jointes texte et image (si le modèle a la vision), sélection depuis un écran (« résumer ce dossier ») |
| D05 | Vie | Conversation, régénération, édition d'un message, partage d'une conversation |
| D06 | Physique | Exclue |
| D07 | Numérique | Pièces jointes lues via l'Archivage (droits vérifiés), jamais stockées chez le fournisseur au-delà de l'appel |
| D08 | Mouvements | Exclue |
| D09 | Opérations de masse | Traitements par lot (résumer 50 documents) : version suivante, via Celery |
| D10 | Sortie | Purge des conversations après P (rétention), export |
| D11 | Conformité | Politique de données, mention IA, journal, supervision humaine, droit d'accès |
| D12 | Organisation | Cloisonnement par entité, fournisseurs par organisation ou entité, droits de l'utilisateur |
| D13 | Collaboration | Partage d'une conversation avec un collègue (lecture) |
| D14 | Interopérabilité | MCP (outils), protocoles des fournisseurs, export des conversations JSON |
| D15 | Publication | Exclue (pas de chatbot public au MVP) ; portail : add-on |
| D16 | Recherche et IA | Cœur du module ; recherche sémantique : add-on RAG |
| D17 | Pilotage | Usage et coût par entité, utilisateur, modèle ; taux d'erreur ; latence |
| D18 | Exploitation | Test de connexion, bascule automatique (repli), santé des fournisseurs, valeurs par défaut idempotentes |

## 1b.5 Carte des sous-domaines

| SD | Sous-domaine | Objets | Fonctions et règles clés |
|----|--------------|--------|--------------------------|
| SD01 | Fournisseurs et pilotes | `AiProvider` (pilote, URL de base, clé chiffrée, organisation, actif, état de santé) | Test de connexion, découverte des modèles quand le protocole le permet, local / distant, pays d'hébergement |
| SD02 | Modèles et capacités | `AiModel` (identifiant, contexte max, outils, vision, flux, embeddings, prix entrée / sortie par million de jetons, devise) | Fiche déclarative, activation par entité |
| SD03 | Routage | `UsageProfile`, `RoutingRule` (usage, entité, niveau de sensibilité → modèle principal + replis) | Repli automatique en cas d'erreur ou de quota, préférence locale pour les données sensibles |
| SD04 | Conversations | `Conversation`, `Message` (rôle, contenu, jetons, modèle), `Attachment` | Flux en direct, contexte de l'écran courant, titres automatiques, partage |
| SD05 | Invites | `PromptTemplate` (code, version, texte, variables, actif) | Invites système livrées et adaptables par entité ; versions conservées |
| SD06 | Politique de données | `DataPolicy` (fournisseur ou famille autorisé par niveau de sensibilité ; champs sensibles jamais envoyés ; masquage d'e-mails, téléphones, numéros d'identité) | Filtre sortant appliqué à chaque appel ; refus explicite si aucun fournisseur autorisé |
| SD07 | Outils et garde-fous | `ToolDefinition` (module, nom, schéma, niveau : lecture / écriture / sensible), `ToolCall` (arguments, résultat, statut, confirmation) | Droits de l'utilisateur vérifiés à chaque appel ; écriture = confirmation ; sensible = confirmation + motif ; contenu des documents traité comme donnée, jamais comme instruction (injection) |
| SD08 | Quotas et coûts | `UsageQuota` (organisation, entité, utilisateur ; jetons, requêtes, coût ; période), `UsageRecord` | Blocage clair au dépassement, alerte à 80 %, compteurs pour la facturation (124) |
| SD09 | Journal et supervision | `AuditLog` du noyau + `UsageRecord` | Qui, quand, quel modèle, quels outils, quelles données ; consultation par l'auditeur |
| SD10 | Exploitation | `defaults.py` (profils, invites, politique prudente par défaut), santé des fournisseurs, purge | Idempotent ; politique par défaut : rien d'envoyé à l'extérieur tant que l'administrateur ne l'a pas autorisé |

## 1b.6 Test de profondeur

- [x] D01–D18 couvertes ou exclues avec raison (D03, D06, D08, D15 exclues).
- [x] Chaque sous-domaine a un référentiel ou paramètre, un cycle de vie, un rapport ou export.
- [x] Matrice de conformité sans élément sans décision.
- [x] Comparaison : aucun manque non justifié (RAG et voix en add-ons).
- [x] Ordre de grandeur : **14 classes** (domaine transversal, l'essentiel des objets métier est dans les modules qui exposent leurs outils).