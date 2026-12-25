# Module 73 — Communication

Boîte de réception unifiée (courriel, WhatsApp, Messenger, Instagram, SMS, chat du site) reliée aux contacts et au CRM, relations presse, annonces internes avec accusé de lecture, éléments de marque et plan de communication.

- **Requiert** : 9 Contacts, 142 CRM.
- **Installation** : ajouter `communication` à `OMNI_ENABLED_MODULES`, `python manage.py migrate`. Les canaux et réponses types sont installés à l'activation.
- **Démo** : `python manage.py seed_commercial_demo`.
- **Tâche** : `python manage.py communication_sweep` toutes les 15 minutes.
- **Écrans** : `/communication/inbox`, `/communication/feed`, `/apps/communication`.
- **Interface publique** : `services.receive(channel=, address=, body=, name=, subject=, external_id=, attachment_url=)`.
- **Tests** : `pytest modules/communication --nomigrations`.

Documentation : `docs/` (cadrage, référentiel, fonctionnalités, configuration, activités, états, classes, traçabilité, administration, utilisateur, recette, API).
