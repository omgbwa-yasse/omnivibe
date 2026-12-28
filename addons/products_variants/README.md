# Add-on `products_variants`

Parent : **products**. Statut : facultatif.

variantes d'articles : attributs (taille, couleur…), valeurs et combinaisons créées comme de vrais articles, avec leur code, leur prix et leur code-barres.

- Écran : `/apps/products_variants` (écran générique du kit sectoriel).
- API : `/api/v1/products_variants/…` (ressources, actions `POST …/<id>/<action>`, schéma `_schema`).
- Droits : `products_variants.view`, `products_variants.manage`, `products_variants.operate`.
- Tests : `addons/products_variants/tests`.
