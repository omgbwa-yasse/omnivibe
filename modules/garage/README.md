# 49 Garage (`modules/garage`) — v0.2.0

Atelier de réparation automobile : rendez-vous, réception signée, devis versionnés, opérations au barème, pointage, ponts, pièces et commandes, sous-traitance, contrôle qualité, livraison facturée, garanties et retours, rappels d'entretien, campagnes de rappel constructeur, véhicules de courtoisie.

- Requiert : 9 Contacts, 17 Ventes, 19 Stock ; facultatif : 18 Achats.
- Écrans : `/apps/garage` (écrans génériques, groupés : Atelier, Clients et véhicules, Après-vente, Référentiels).
- Interface pour les autres modules : `services.open_repair_order(...)` ; événement `garage.order.delivered`.
- Configuration : [docs/03-configuration.md](docs/03-configuration.md), guide [docs/administration.md](docs/administration.md).
- Tâche planifiée : `python manage.py garage_daily`.
- Tests : `python -m pytest modules/garage`.
