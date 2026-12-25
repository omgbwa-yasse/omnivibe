# 142 CRM (`modules/crm`) — v0.1.0

Relation client et pipeline commercial : pistes notées, attribuées automatiquement (tour à tour, pondéré, par territoire), doublons et fusion, comptes reconnus par le domaine de l'email, opportunités sur des pipelines à étapes paramétrables (probabilité, montant pondéré, champs requis), kanban glisser-déposer, gagné / perdu avec motifs, devis dans le module 17, activités, séquences de relance, formulaires de capture pour les sites web, objectifs, entonnoir et prévisions. Conçu après un benchmark de monday CRM.

- Requiert : 9 Contacts, 17 Ventes. Facultatif : 140 Passerelle IA, 24 Marketing, 73 Communication.
- Écrans : `/apps/crm` (tableau de bord et listes), `/crm/pipeline` (kanban), `/crm/reports` (entonnoir et prévisions).
- Endpoint public : `POST /api/v1/crm/capture/<clé>` (formulaire de capture).
- Interface : `services.create_lead(...)` ; événements `crm.*` (voir le manifeste).
- Configuration : [docs/03-configuration.md](docs/03-configuration.md), guide [docs/administration.md](docs/administration.md).
- Tâche planifiée : `python manage.py crm_daily` (6 h).
- Démo : `python manage.py seed_commercial_demo`.
- Tests : `python -m pytest modules/crm --nomigrations`.
