# Add-on `legal_contracts`

Parent : **legal**. Statut : facultatif.

lien entre dossiers juridiques et contrats : contrats en litige, contrat à l'origine d'un dossier.

- Écran : `/apps/legal_contracts` (écran générique du kit sectoriel).
- API : `/api/v1/legal_contracts/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `legal_contracts.view`, `legal_contracts.manage`, `legal_contracts.operate`.
- Tests : `addons/legal_contracts/tests`.
