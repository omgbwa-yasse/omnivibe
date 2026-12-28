# Add-on `rental_online`

Parent : **vehicle_rental**. Statut : facultatif.

réservation de véhicules de location en ligne : catégories disponibles, devis, réservation créée dans le module, suivi sur le portail.

- Écran : `/apps/rental_online` (écran générique du kit sectoriel).
- API : `/api/v1/rental_online/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `rental_online.view`, `rental_online.manage`, `rental_online.operate`.
- Tests : `addons/rental_online/tests`.
