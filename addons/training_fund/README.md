# Add-on `training_fund`

Parent : **training**. Statut : facultatif.

financement des formations (FNE, OPCO, bailleur) : demande, accord, versement, reste à charge.

- Écran : `/apps/training_fund` (écran générique du kit sectoriel).
- API : `/api/v1/training_fund/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `training_fund.view`, `training_fund.manage`, `training_fund.operate`.
- Tests : `addons/training_fund/tests`.
