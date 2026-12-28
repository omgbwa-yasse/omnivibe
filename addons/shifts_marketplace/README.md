# Add-on `shifts_marketplace`

Parent : **shifts**. Statut : facultatif.

bourse aux créneaux : un salarié propose son créneau, un collègue le prend, le responsable valide.

- Écran : `/apps/shifts_marketplace` (écran générique du kit sectoriel).
- API : `/api/v1/shifts_marketplace/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `shifts_marketplace.view`, `shifts_marketplace.manage`, `shifts_marketplace.operate`.
- Tests : `addons/shifts_marketplace/tests`.
