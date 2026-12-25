# 36 Livraisons et flotte (`fleet`)

Flotte de l'entreprise (véhicules, chauffeurs et permis, documents et échéances, kilométrage, carburant et consommation, dépenses, sinistres, entretiens périodiques) et livraisons de l'entreprise (tournées contrôlées, exécution sur téléphone avec preuve de livraison signée, échecs et reprogrammation, lien public de suivi).

- **Dépendances** : noyau seulement. Contacts (9) facultatif : destinataire repris d'un contact.
- **Installation** : ajouter `fleet` à `OMNI_ENABLED_MODULES`, lancer `migrate` puis `fleet_defaults`. Planifier `fleet_daily` chaque jour.
- **Configuration** : [docs/03-configuration.md](docs/03-configuration.md), [docs/administration.md](docs/administration.md).
- **Utilisation** : [docs/utilisateur.md](docs/utilisateur.md) ; recette dans [docs/recette/](docs/recette/).
- **API** : `/api/v1/fleet/…` ([docs/07-tracabilite.md](docs/07-tracabilite.md)) ; suivi public `GET /api/v1/fleet/track/{code}`.
- **Événements** : `fleet.delivery_created`, `delivery_delivered`, `delivery_failed`, `round_planned`, `round_started`, `round_completed`, `document_expiring`, `document_expired`, `licence_expiring`, `service_due`, `fuel_anomaly`, `incident_reported`.
- **Écrans** : `/fleet` (livraisons), `/fleet/deliveries/{id}`, `/fleet/rounds`, `/fleet/rounds/{id}`, `/fleet/my` (chauffeur), `/fleet/vehicles`, `/fleet/vehicles/{id}`, `/fleet/settings`.

Distinct du 93 Coursier (sociétés de messagerie), du 63 Location de véhicules et du 49 Garage.
