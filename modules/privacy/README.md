# 125 Protection des données personnelles (`privacy`)

Registre des traitements (art. 30 RGPD), analyses d'impact, demandes d'exercice des droits avec leurs délais, violations de données et leur notification à l'autorité de contrôle. Conçu pour le RGPD et les lois inspirées (loi camerounaise 2024-017, loi sénégalaise 2008-12, loi ivoirienne 2013-450…) : les délais sont des paramètres.

- **Dépendances** : noyau seulement. Les autres modules peuvent déclarer où se trouvent les données d'une personne (point d'extension `personal_data_finders`) ; Contacts et comptes utilisateurs sont livrés.
- **Installation** : ajouter `privacy` à `OMNI_ENABLED_MODULES`, lancer `migrate` puis `privacy_defaults`. Planifier `privacy_daily` toutes les heures.
- **Configuration** : [docs/03-configuration.md](docs/03-configuration.md), [docs/administration.md](docs/administration.md).
- **Utilisation** : [docs/utilisateur.md](docs/utilisateur.md) ; recette dans [docs/recette/](docs/recette/).
- **API** : `/api/v1/privacy/…` ([docs/07-tracabilite.md](docs/07-tracabilite.md)).
- **Événements** : `privacy.request_received`, `request_assigned`, `request_answered`, `request_due_soon`, `request_overdue`, `breach_declared`, `breach_deadline`, `breach_closed`, `processing_activated`, `dpia_submitted`, `review_due`.
- **Écrans** : `/privacy` (registre), `/privacy/processings/{id}`, `/privacy/requests`, `/privacy/requests/{id}`, `/privacy/breaches`, `/privacy/breaches/{id}`, `/privacy/settings` (rapports, catégories).
