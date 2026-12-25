# communication_meta — Fonctionnalités

| Code | Fonctionnalité | MoSCoW |
|------|----------------|--------|
| F-M01 | Recevoir les événements de Meta (messages, accusés) | Doit |
| F-M02 | Envoyer les réponses de la boîte par l'API Graph | Doit |
| F-M03 | Envoyer un modèle WhatsApp approuvé hors fenêtre | Doit |
| F-M04 | Simulateur pour les comptes de démonstration | Doit |
| F-M05 | Gérer les comptes connectés, tester, synchroniser les modèles | Doit |

## Règles de gestion

| Code | Règle | Paramètre |
|------|-------|-----------|
| RG-M01 | Un compte relie un canal du bon type (whatsapp, ou facebook avec un canal instagram créé si besoin) ; un canal n'a qu'un compte actif ; un compte « meta » a ses identifiants, son jeton et le secret de l'application ; un secret vide à la modification garde l'ancien | — |
| RG-M02 | Le test de connexion interroge Meta avec le jeton enregistré ; le résultat alimente C02 | — |
| RG-M03 | Le webhook répond au défi de Meta seulement avec le bon jeton de vérification ; tout événement sans signature valide est refusé (403) | — |
| RG-M04 | WhatsApp : réponse libre pendant P01 heures après le dernier message du client, ensuite modèle approuvé seulement. Messenger et Instagram : réponse libre 24 h, puis avec l'étiquette HUMAN_AGENT jusqu'à 7 jours, ensuite refus | P01 |
| RG-M05 | Un modèle envoyé est approuvé et toutes ses variables sont remplies | — |
| RG-M06 | Une pièce reçue est copiée dans Omni ou gardée en lien ; seuls les domaines de Meta sont téléchargés, 25 Mo au plus | P03 |
| RG-M07 | Accusés dans l'ordre envoyé → remis → lu, jamais en arrière ; « échec » garde le code et le motif de Meta et marque le message en échec | — |
| RG-M08 | Le simulateur n'existe que pour un compte de démonstration ; il signe ses événements comme Meta | — |
| — | Un message déjà reçu (même identifiant) n'est pas recréé ; les échos de nos propres envois sont ignorés ; un événement d'un autre numéro est ignoré | — |
| — | P02 : à chaque réponse WhatsApp, le dernier message du client est marqué lu chez lui | P02 |

## Critères d'acceptation (tests)

- Étant donné un appel non signé, quand il arrive au webhook, alors il est refusé et rien n'est créé (`test_rgm03_*`).
- Étant donné un message WhatsApp reçu deux fois, alors la conversation n'a qu'un message (`test_fm01_*`).
- Étant donné un message lu puis un accusé « remis » en retard, alors l'état reste « lu » (`test_fm02_*`).
- Étant donné un client silencieux depuis 25 h sur WhatsApp, quand l'agent répond librement, alors la réponse est refusée ; un modèle approuvé, lui, part (`test_rgm04_*`).
- Étant donné un client Messenger silencieux depuis 2 jours, alors la réponse part avec HUMAN_AGENT ; après 8 jours elle est refusée (`test_messenger_*`).

## Droits

| Action | Droit |
|--------|-------|
| Gérer les comptes, tester, synchroniser, simuler | `communication.admin` |
| Voir l'état d'une conversation | `communication.view_conversation` |
| Envoyer un modèle | `communication.reply_conversation` |
