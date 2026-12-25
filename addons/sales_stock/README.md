# Add-on — Sorties de stock des ventes (`sales_stock`)

Parents : **17 Ventes** et **Stock**. Statut : facultatif.

- **Ce qu'il fait** : une facture validée sort ses articles stockés de l'entrepôt (tout ou rien) ; une annulation les remet. Un avoir ne bouge rien. Un échec est tracé et ne bloque jamais la vente.
- **Réglages** : P01 `issue_on_invoice` (sortir à la validation), P02 `warehouse_code` (entrepôt, sinon celui par défaut).
- **API** : `GET sales_stock/documents/<id>/availability`, `GET sales_stock/issues?entity=`, `POST sales_stock/issues/<id>/retry`.
- **Écran** : `/sales-stock` (bouton « Sorties de stock » de l'application Ventes).
- **Commande** : `python manage.py sales_stock_retry` (relance les échecs).
- **Tests** : `pytest addons/sales_stock --nomigrations`.
- **Démo** : `python manage.py seed_wave3_demo` (remplit les quatre écrans de la vague 3 ; relançable).
- **RG07** : une facture créée par la caisse (`pos:`) ou une intervention terrain (`field_service:`) ne sort rien : ces modules ont déjà sorti le stock.
