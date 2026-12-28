# Add-on `maintenance_iot`

Parent : **maintenance**. Statut : facultatif.

relevés automatiques de compteurs par capteurs connectés : jeton par capteur, seuils d'alerte, demande d'intervention automatique.

- Écran : `/apps/maintenance_iot` (écran générique du kit sectoriel).
- API : `/api/v1/maintenance_iot/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `maintenance_iot.view`, `maintenance_iot.manage`, `maintenance_iot.operate`.
- Tests : `addons/maintenance_iot/tests`.
