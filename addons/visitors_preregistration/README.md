# Add-on `visitors_preregistration`

Parent : **visitors**. Statut : facultatif.

préinscription des visiteurs par l'hôte : invitation avec QR, arrivée en un geste à l'accueil, liste des visiteurs attendus.

- Écran : `/apps/visitors_preregistration` (écran générique du kit sectoriel).
- API : `/api/v1/visitors_preregistration/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `visitors_preregistration.view`, `visitors_preregistration.manage`, `visitors_preregistration.operate`.
- Tests : `addons/visitors_preregistration/tests`.
