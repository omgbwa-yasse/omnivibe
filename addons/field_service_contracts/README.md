# Add-on `field_service_contracts`

Parent : **field_service**. Statut : facultatif.

contrats de service : sites couverts, heures incluses, délai d'intervention, interventions couvertes non facturées.

- Écran : `/apps/field_service_contracts` (écran générique du kit sectoriel).
- API : `/api/v1/field_service_contracts/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `field_service_contracts.view`, `field_service_contracts.manage`, `field_service_contracts.operate`.
- Tests : `addons/field_service_contracts/tests`.
