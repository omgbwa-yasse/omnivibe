# Add-on `training_reviews`

Parent : **training**. Statut : facultatif.

évaluation à froid : questionnaire envoyé N jours après la session, réponses du salarié et du manager.

- Écran : `/apps/training_reviews` (écran générique du kit sectoriel).
- API : `/api/v1/training_reviews/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `training_reviews.view`, `training_reviews.manage`, `training_reviews.operate`.
- Tests : `addons/training_reviews/tests`.
