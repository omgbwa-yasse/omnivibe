# Add-on — Connecteur WhatsApp Business et Meta (`communication_meta`)

Module parent : **73 Communication**. Statut : facultatif.

Les messages WhatsApp, Messenger et Instagram arrivent dans la boîte de réception par le webhook de Meta (vérifié et signé). Les réponses repartent par l'API Graph, avec la règle des 24 heures, les modèles approuvés et les accusés de remise et de lecture.

- **Installation** : ajouter `communication_meta` à `OMNI_ENABLED_MODULES`, `python manage.py migrate`, redémarrer le serveur, puis installer l'add-on pour l'entité depuis /marketplace.
- **Écran** : `/communication/meta` (comptes connectés) ; dans `/communication/inbox`, état de chaque message, bandeau de la fenêtre de 24 heures et choix du modèle.
- **Secrets** : jeton d'accès et secret de l'application chiffrés en base compte par compte (`omni/core/secrets.py`, clé `OMNI_SECRETS_KEY`), jamais renvoyés par l'API.
- **Variables d'environnement** : `OMNI_PUBLIC_API_URL` (adresse publique affichée pour le webhook), `OMNI_SECRETS_KEY` (obligatoire en production).
- **Démo** : `python manage.py seed_commercial_demo`.
- **Tests** : `pytest addons/communication_meta --nomigrations`.
- **Points d'extension utilisés** : `communication.services.SEND_GUARDS` et `SENDERS` (ajoutés au module 73 pour les connecteurs), `communication.services.receive` et `reply`.

Documentation : `docs/`.
