# Add-on `attendance_geofence`

Parent : **attendance**. Statut : facultatif.

pointage mobile géolocalisé : zones autorisées, rayon, précision GPS, refus hors zone.

- Écran : `/apps/attendance_geofence` (écran générique du kit sectoriel).
- API : `/api/v1/attendance_geofence/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `attendance_geofence.view`, `attendance_geofence.manage`, `attendance_geofence.operate`.
- Tests : `addons/attendance_geofence/tests`.
