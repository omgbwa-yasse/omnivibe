# Add-on `search_fulltext`

Parent : **search**. Statut : facultatif.

Recherche dans le texte des pièces jointes de tous les modules, avec extraits et respect des droits.

- Écran : `/apps/search_fulltext` (écran générique du kit sectoriel).
- API : `/api/v1/search_fulltext/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `search_fulltext.view`, `search_fulltext.manage`, `search_fulltext.operate`.
- Tests : `addons/search_fulltext/tests`.
