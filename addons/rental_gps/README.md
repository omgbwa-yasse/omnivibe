# Add-on `rental_gps`

Parent : **vehicle_rental**. Statut : facultatif.

traceurs GPS des véhicules de location : positions, vitesse, sortie de zone et déplacement hors contrat signalés.

- Écran : `/apps/rental_gps` (écran générique du kit sectoriel).
- API : `/api/v1/rental_gps/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `rental_gps.view`, `rental_gps.manage`, `rental_gps.operate`.
- Tests : `addons/rental_gps/tests`.
