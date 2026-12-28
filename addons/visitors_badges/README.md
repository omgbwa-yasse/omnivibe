# Add-on `visitors_badges`

Parent : **visitors**. Statut : facultatif.

badge visiteur imprimable avec QR code : nom, société, hôte, site, validité ; le QR permet d'enregistrer le départ.

- Écran : `/apps/visitors_badges` (écran générique du kit sectoriel).
- API : `/api/v1/visitors_badges/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `visitors_badges.view`, `visitors_badges.manage`, `visitors_badges.operate`.
- Tests : `addons/visitors_badges/tests`.
