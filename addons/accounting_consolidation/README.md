# Add-on `accounting_consolidation`

Parent : **accounting**. Statut : facultatif.

consolidation de groupe : périmètre, pourcentages, méthodes (intégration globale, proportionnelle), conversion, éliminations intragroupe.

- Écran : `/apps/accounting_consolidation` (écran générique du kit sectoriel).
- API : `/api/v1/accounting_consolidation/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `accounting_consolidation.view`, `accounting_consolidation.manage`, `accounting_consolidation.operate`.
- Tests : `addons/accounting_consolidation/tests`.
