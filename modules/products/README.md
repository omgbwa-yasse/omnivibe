# 120 Produits et services

Module du noyau : le **catalogue central** d'articles et de services partagé par tous les modules (ventes, achats, stock, caisse, facturation des prestations d'une mairie…).

## Ce qu'il contient

- **Article ou service** :
  - code (saisi, ou automatique selon P01, sans trou), désignation, description ;
  - catégorie, unité de mesure ;
  - prix de vente et prix d'achat (montants décimaux, jamais de virgule flottante), devise ISO 4217 (celle de l'entité par défaut) ;
  - code-barres (unique dans l'entité).
- **Cycle de vie** : actif → archivé → réactivé. Pas de suppression : un article cité par un document doit rester lisible.
- **Prix** : chaque changement est journalisé avec l'ancien et le nouveau prix ; l'événement `product.price_changed` est émis.
- **Prix d'achat** : champ sensible, masqué par l'API sans le droit `products.view_purchase_price`.
- **Listes de valeurs par entité** : unités de mesure et catégories.
  - Livrées pour chaque entité : unité, heure, jour, kg, litre, mètre, m², lot, forfait ; marchandises, fournitures, prestations.
  - Une valeur désactivée reste sur les articles existants mais ne peut plus être choisie.
- **Branché sur le noyau** : recherche globale (code, désignation, code-barres) et assistant d'import (« Articles et services »).

## Configuration

| Code | Réglage | Défaut |
|------|---------|--------|
| P01 | Format du code automatique | `P-{SEQ:5}` (verrouillé après le premier article) |
| P02 | Unité proposée par défaut | `u` |

- C01 (bloquant) : au moins une unité active.
- C02 (bloquant) : format de code valide.

## Droits

`view_product`, `add_product`, `change_product`, `archive_product`, `view_purchase_price`, `admin` (unités, catégories, paramètres).

## API et écrans

- `GET|POST /api/v1/products/items` (filtres `q`, `kind`, `category`, `state=active|archived|all`).
- `GET|PATCH /products/items/{id}`.
- `POST …/archive`, `POST …/restore`, `GET …/history`.
- `GET|POST|PATCH /products/units`, `GET|POST|PATCH /products/categories`.
- Écrans : **Catalogue** (`/products`) : liste, fiche avec historique des prix, création, modification ; **Unités et catégories** (`/products/settings`).
- Données de démonstration : `python manage.py seed_products_demo` (actes d'état civil, location de salle, fournitures).

## Contrôles (29/11/2026)

- pytest (projet) : 417 tests réussis, 22 ignorés.
- Module : 19 tests ; couverture : services 98 %, API 99 %, sérialiseurs 100 %, sélecteurs 94 %.
- Absence de requêtes N+1 vérifiée.
- ruff, mypy, migrations, `check-deps`, tsc, ESLint, Prettier : aucune erreur.
- Essai réel :
  - catalogue de démonstration en FCFA ;
  - prix d'achat visible pour le SG et masqué pour le chef du service technique ;
  - changement de prix 3 500 → 3 800 affiché dans l'historique ;
  - article trouvé par la recherche globale.

## Limites

- Variantes (taille, couleur), listes de prix par client, images : add-ons prévus.
- Taxes : attendent le module 26 Moteur fiscal.
- Stock : module 36 (le catalogue ne gère pas de quantités).