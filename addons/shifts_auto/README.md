# Add-on `shifts_auto`

Parent : **shifts**. Statut : facultatif.

planification automatique : remplit un planning brouillon à partir des besoins par poste, en équilibrant les heures et en respectant les règles du planning.

- Écran : `/apps/shifts_auto` (écran générique du kit sectoriel).
- API : `/api/v1/shifts_auto/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `shifts_auto.view`, `shifts_auto.manage`, `shifts_auto.operate`.
- Tests : `addons/shifts_auto/tests`.
