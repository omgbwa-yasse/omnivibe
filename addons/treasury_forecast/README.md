# Add-on `treasury_forecast`

Parent : **treasury**. Statut : facultatif.

prévision de trésorerie à 13 semaines : soldes, créances et dettes échues, prévisions, scénarios.

- Écran : `/apps/treasury_forecast` (écran générique du kit sectoriel).
- API : `/api/v1/treasury_forecast/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `treasury_forecast.view`, `treasury_forecast.manage`, `treasury_forecast.operate`.
- Tests : `addons/treasury_forecast/tests`.
