# 64 Transport de voyageurs (`modules/passenger_transport`) — v0.2.0

Billetterie d'autocars par segment, réservations de places, types de voyageurs, horaires-types, équipages et temps de conduite, documents des bus, embarquement par scan, manifeste, bagages, colis suivis avec code de retrait et frais de garde, versements d'agence, réclamations, incidents et frais de voyage, maintenance au garage.

- Requiert : 9 Contacts, 17 Ventes, 20 Caisse ; facultatif : 49 Garage.
- Écrans : `/apps/passenger_transport` (Ventes, Voyages, Colis, Réseau, Flotte et équipages).
- Tâche : `python manage.py passenger_transport_daily`.
- Tests : `python -m pytest modules/passenger_transport`.
