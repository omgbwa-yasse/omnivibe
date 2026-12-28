# Add-on `legal_accounting`

Parent : **legal**. Statut : facultatif.

provisions pour risques des dossiers juridiques passées en comptabilité : dotation, ajustement, reprise à la clôture.

- Écran : `/apps/legal_accounting` (écran générique du kit sectoriel).
- API : `/api/v1/legal_accounting/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `legal_accounting.view`, `legal_accounting.manage`, `legal_accounting.operate`.
- Tests : `addons/legal_accounting/tests`.
