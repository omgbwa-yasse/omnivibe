# Add-on `calendar_rooms`

Parent : **calendar**. Statut : facultatif.

salles et matériel réservables depuis l'agenda : capacité, équipements, aucune double réservation, validation pour les ressources protégées.

- Écran : `/apps/calendar_rooms` (écran générique du kit sectoriel).
- API : `/api/v1/calendar_rooms/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `calendar_rooms.view`, `calendar_rooms.manage`, `calendar_rooms.operate`.
- Tests : `addons/calendar_rooms/tests`.
