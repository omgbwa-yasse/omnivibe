# Add-on `studio_portal`

Parent : **studio**. Statut : facultatif.

Les objets créés dans le Studio exposés au portail client : liste, consultation et dépôt de demandes.

- Écran : `/apps/studio_portal` (écran générique du kit sectoriel).
- API : `/api/v1/studio_portal/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `studio_portal.view`, `studio_portal.manage`, `studio_portal.operate`.
- Tests : `addons/studio_portal/tests`.
