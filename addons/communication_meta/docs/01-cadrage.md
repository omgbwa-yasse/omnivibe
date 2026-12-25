# communication_meta — Cadrage

| # | Information | Décision |
|---|-------------|----------|
| 1 | Nom | Connecteur WhatsApp Business et Meta |
| 2 | Type | Add-on facultatif du module 73 Communication |
| 3 | Problème | Sans connecteur, les réponses WhatsApp, Messenger et Instagram sont « à envoyer à la main » et les messages entrants doivent être recopiés |
| 3 | Objectifs | 100 % des messages Meta dans la boîte ; 0 réponse refusée par Meta pour fenêtre fermée ; état de remise visible |
| 4 | Utilisateurs | Administrateur du module (comptes), agents (réponses, modèles) |
| 5 | Requiert | 73 Communication |
| 7 | Contraintes | Règles de Meta (24 heures, modèles approuvés, tag HUMAN_AGENT 7 jours), signature des webhooks, secrets chiffrés, données personnelles des expéditeurs |
| 8 | Hors périmètre | Campagnes WhatsApp en masse (24 Marketing), commentaires des publications, appels WhatsApp, agent conversationnel (140), routage d'une seule application Meta partagée entre plusieurs clients |
| 9 | Volumes | Jusqu'à 2 000 messages par jour et par entité |

**Hypothèse** : chaque compte a sa propre adresse de webhook (`/api/v1/communication_meta/webhook/<clé>`) et le secret de son application Meta.
