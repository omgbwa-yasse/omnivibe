# 73 Communication — Guide d'administration

1. **Canaux** (Communication > Canaux) : les quatre canaux livrés sont actifs. Pour chacun, renseignez l'adresse ou le numéro, le délai de première réponse et l'option « créer une piste CRM ». Copiez la **clé du webhook** et donnez au fournisseur (WhatsApp Business, Meta, formulaire de chat) l'adresse `https://<votre-omni>/api/v1/communication/inbound/<clé>`. Il envoie un JSON `{"from", "name", "body", "subject", "external_id", "attachment_url"}`.
2. **Agents** : ajoutez les agents de chaque canal. Les nouvelles conversations vont à l'agent le moins chargé ; sans agent, à l'agent par défaut du canal.
3. **Réponses types** : adaptez les textes livrés et ajoutez les vôtres. Le raccourci sert dans la boîte (`/bonjour`).
4. **Paramètres** P01 à P07 (voir 03-configuration.md). Pour une petite structure sans direction séparée, désactivez P05.
5. **Contacts presse** : ajoutez les journalistes avec leurs listes (`economie,tech`). Un communiqué vise une liste, ou tous les contacts actifs.
6. **Tâche** : planifiez `communication_sweep` toutes les 15 minutes.

Configuration type : PME (1 canal courriel, 1 WhatsApp, 2 agents, P02 = 240) ; organisation (4 canaux, une équipe par canal, P02 = 60, P05 activé).
