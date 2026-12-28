# Add-on `passenger_fleet`

Parent : **passenger_transport**. Statut : facultatif.

lien entre les cars du transport de voyageurs et la flotte : kilométrage repris, car indisponible en flotte refusé sur un voyage, documents suivis.

- Écran : `/apps/passenger_fleet` (écran générique du kit sectoriel).
- API : `/api/v1/passenger_fleet/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `passenger_fleet.view`, `passenger_fleet.manage`, `passenger_fleet.operate`.
- Tests : `addons/passenger_fleet/tests`.
