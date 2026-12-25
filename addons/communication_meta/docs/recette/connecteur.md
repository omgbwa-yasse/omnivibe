# Recette — Connecteur WhatsApp Business et Meta

| # | Données de départ | Action | Résultat attendu | OK/KO |
|---|-------------------|--------|------------------|-------|
| 1 | Compte de démonstration WhatsApp | Simuler un message reçu | Nouvelle conversation dans la boîte, nom et numéro du client | |
| 2 | Conversation WhatsApp ouverte | Répondre | Réponse « ✓ envoyé » | |
| 3 | Réponse envoyée | Simuler remise et lecture | Réponse « ✓✓ lu » | |
| 4 | Client silencieux depuis plus de 24 h | Ouvrir la conversation | Bandeau d'alerte, choix du modèle à la place de la réponse libre | |
| 5 | Modèle à 2 variables | Envoyer avec une seule variable | Refus | |
| 6 | Compte Meta réel | Déclarer le webhook dans l'application Meta | « Webhook vérifié par Meta » | |
| 7 | Compte Meta réel | Envoyer au webhook un appel sans signature | Refus 403, aucun message créé | |
| 8 | Jeton enregistré | Ouvrir l'écran ou l'API des comptes | Le jeton n'apparaît nulle part (seulement « enregistré ») | |
| 9 | Page de démonstration | Simuler un message Instagram | Conversation sur le canal Instagram | |
| 10 | Mauvais jeton | Tester la connexion | Échec avec le message de Meta ; contrôle C02 non satisfait | |
