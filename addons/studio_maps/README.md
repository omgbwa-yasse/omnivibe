# Add-on `studio_maps`

Parent : **studio**. Statut : facultatif.

Vue carte des objets Studio géolocalisés (latitude, longitude ou adresse), avec filtres.

- Écran : `/apps/studio_maps` (écran générique du kit sectoriel).
- API : `/api/v1/studio_maps/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `studio_maps.view`, `studio_maps.manage`, `studio_maps.operate`.
- Tests : `addons/studio_maps/tests`.
