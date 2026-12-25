# 73 Communication — Cadrage

| # | Information | Décision |
|---|-------------|----------|
| 1 | Numéro et nom | 73 Communication (`modules/communication`) |
| 2 | Type | Module de base, groupe commercial (avec 142 CRM et 24 Marketing) |
| 3 | Problème résolu | Les messages des clients arrivent par courriel, WhatsApp, Messenger, Instagram et chat du site sans être suivis. Les communiqués, les annonces internes et la charte sont gérés hors outil. |
| 3 | Objectifs mesurables | Délai de première réponse suivi par canal (P02), taux de conversations en retard, satisfaction moyenne, retombées presse et audience, taux de lecture des annonces |
| 4 | Utilisateurs | Agents de la boîte de réception, chargé de communication, attaché de presse, direction (validation des communiqués), tous les salariés (annonces) |
| 5 | Modules requis | 9 Contacts, 142 CRM (création de pistes pour un expéditeur inconnu, rattachement aux opportunités) |
| 6 | Add-ons | Connecteurs WhatsApp Business et Meta (envoi automatique au lieu de « à envoyer à la main ») ; la publication sur les réseaux sociaux est dans le calendrier de contenu du module 24 |
| 7 | Contraintes | Données personnelles des expéditeurs (module 125), embargo des communiqués |
| 8 | MVP | Boîte de réception unifiée, réponses types, délais, résolution et satisfaction ; relations presse ; annonces internes avec accusé de lecture ; éléments de marque ; plan de communication |
| 8 | Hors périmètre | Centre d'appels (téléphonie), veille des réseaux sociaux, chatbot (passerelle IA 140) |
| 9 | Volumes | 50 à 2 000 messages par jour et par entité |

**Hypothèses** : un canal reçoit ses messages par un webhook public à clé (`/communication/inbound/<clé>`) ; l'envoi par courriel passe par le serveur de messagerie d'Omni, les autres canaux sont marqués « à envoyer à la main » tant que leur connecteur n'est pas installé.
