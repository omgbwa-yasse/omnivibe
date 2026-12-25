# 63 Location de véhicules (`modules/vehicle_rental`) — v0.2.0

Location courte durée : agences et allers simples, catégories (ACRISS), saisons et dégressivité, options et rachats de franchise, conducteurs et liste de refus, réservations, contrats, conducteurs additionnels, prolongations, états des lieux signés, dommages dans la franchise, cautions, contraventions, transferts, immobilisations reliées au garage, sinistres.

- Requiert : 9 Contacts, 17 Ventes, 21 Contrats ; facultatif : 49 Garage.
- Écrans : `/apps/vehicle_rental` (groupes Locations, Flotte, Après location, Référentiels).
- Événements consommés : `garage.order.delivered`.
- Configuration : [docs/03-configuration.md](docs/03-configuration.md), guide [docs/administration.md](docs/administration.md).
- Tâche planifiée : `python manage.py vehicle_rental_daily`.
- Tests : `python -m pytest modules/vehicle_rental`.
