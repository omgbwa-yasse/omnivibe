# Add-on `calendar_video`

Parent : **calendar**. Statut : facultatif.

lien de visioconférence sur un événement : Jitsi généré automatiquement, ou lien Meet / Teams / Zoom saisi et vérifié.

- Écran : `/apps/calendar_video` (écran générique du kit sectoriel).
- API : `/api/v1/calendar_video/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `calendar_video.view`, `calendar_video.manage`, `calendar_video.operate`.
- Tests : `addons/calendar_video/tests`.
