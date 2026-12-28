# Add-on `projects_client_portal`

Parent : **projects**. Statut : facultatif.

suivi de projet par le client sur le portail : avancement, jalons, documents partagés et validation des livrables.

- Écran : `/apps/projects_client_portal` (écran générique du kit sectoriel).
- API : `/api/v1/projects_client_portal/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `projects_client_portal.view`, `projects_client_portal.manage`, `projects_client_portal.operate`.
- Tests : `addons/projects_client_portal/tests`.
