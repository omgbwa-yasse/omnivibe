# Recette — Boîte de réception

| # | Données de départ | Action | Résultat attendu | OK/KO |
|---|-------------------|--------|------------------|-------|
| 1 | Canal WhatsApp avec 2 agents | Envoyer un message au webhook d'un numéro inconnu | Conversation CV-… créée, piste CRM créée, attribuée à l'agent le moins chargé | |
| 2 | Conversation ouverte | Le même numéro réécrit | Le message s'ajoute au même fil, non lus +1 | |
| 3 | Même `external_id` envoyé deux fois | Rejouer le webhook | Un seul message | |
| 4 | Conversation courriel | Répondre avec `/bonjour` | Courriel envoyé, texte avec le nom du client, statut « en attente du client » | |
| 5 | Conversation WhatsApp | Répondre | Message « à envoyer à la main » | |
| 6 | Échéance dépassée | Lancer `communication_sweep` | Conversation dans « En retard » | |
| 7 | Conversation résolue depuis 15 jours | Lancer `communication_sweep` | Conversation close | |
