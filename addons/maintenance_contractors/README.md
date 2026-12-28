# Add-on `maintenance_contractors`

Parent : **maintenance**. Statut : facultatif.

sous-traitants de maintenance : contrats, habilitations, délais d'intervention, devis et évaluation par ordre de travail.

- Écran : `/apps/maintenance_contractors` (écran générique du kit sectoriel).
- API : `/api/v1/maintenance_contractors/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `maintenance_contractors.view`, `maintenance_contractors.manage`, `maintenance_contractors.operate`.
- Tests : `addons/maintenance_contractors/tests`.
