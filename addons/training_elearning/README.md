# Add-on `training_elearning`

Parent : **training**. Statut : facultatif.

relie une formation à un cours en ligne : inscription automatique et résultat reporté à la fin du cours.

- Écran : `/apps/training_elearning` (écran générique du kit sectoriel).
- API : `/api/v1/training_elearning/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `training_elearning.view`, `training_elearning.manage`, `training_elearning.operate`.
- Tests : `addons/training_elearning/tests`.
