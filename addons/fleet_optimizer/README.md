# Add-on `fleet_optimizer`

Parent : **fleet**. Statut : facultatif.

optimisation des tournées : coordonnées des points de livraison, ordre le plus court depuis le dépôt, distance estimée.

- Écran : `/apps/fleet_optimizer` (écran générique du kit sectoriel).
- API : `/api/v1/fleet_optimizer/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `fleet_optimizer.view`, `fleet_optimizer.manage`, `fleet_optimizer.operate`.
- Tests : `addons/fleet_optimizer/tests`.
