# Add-on `collections_legal`

Parent : **collections**. Statut : facultatif.

recouvrement contentieux : mise en demeure, injonction de payer, huissier, jugement, exécution, frais et sommes recouvrées.

- Écran : `/apps/collections_legal` (écran générique du kit sectoriel).
- API : `/api/v1/collections_legal/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `collections_legal.view`, `collections_legal.manage`, `collections_legal.operate`.
- Tests : `addons/collections_legal/tests`.
