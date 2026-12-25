# Connecteurs des circuits

Webhooks reçus et actions vers Slack, Teams, Google Chat ou une API.

- Webhook reçu : adresse privée, signature HMAC facultative, taille limitée ; publie `workflows_connectors.received` (champ `hook`) pour les déclencheurs, et peut lancer un circuit.
- Action externe : événement (ou préfixe `module.*`), conditions des déclencheurs, modèle `{champ}`, adresse chiffrée, envoi par l'expéditeur anti-SSRF du module 7, 4 nouvelles tentatives.
- En `demo` rien ne part : le message est gardé « prêt ». Les webhooks du module 7 restent l'outil des intégrateurs.
