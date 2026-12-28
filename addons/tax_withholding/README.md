# Add-on `tax_withholding`

Parent : **tax_engine**. Statut : facultatif.

retenues à la source (précompte, IR sur honoraires, TVA retenue) : calcul, attestations, déclaration mensuelle.

- Écran : `/apps/tax_withholding` (écran générique du kit sectoriel).
- API : `/api/v1/tax_withholding/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `tax_withholding.view`, `tax_withholding.manage`, `tax_withholding.operate`.
- Tests : `addons/tax_withholding/tests`.
