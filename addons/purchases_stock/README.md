# Add-on — Réassort par les achats (`purchases_stock`)

Parents : **Achats** et **Stock**. Statut : facultatif. Aucune table propre.

- **Ce qu'il fait** : à commander = maximum de la règle − disponible − déjà en commande (commandes confirmées, partiellement reçues, brouillons « reassort »). Le fournisseur retenu est le moins cher ou le plus rapide (P02), en respectant sa quantité minimale. Un brouillon par fournisseur et entrepôt ; un brouillon existant est mis à jour.
- **Réglages** : P01 `auto_draft` (brouillon automatique sur `stock.below_minimum`), P02 `supplier_choice` (`price` ou `lead_time`).
- **API** : `GET purchases_stock/proposal?entity=`, `POST purchases_stock/orders`.
- **Écran** : `/restock` (bouton « Réassort » de l'application Achats).
- **Commande** : `python manage.py purchases_restock`.
- La réception en stock était déjà native dans Achats.
- **Démo** : `python manage.py seed_wave3_demo` (remplit les quatre écrans de la vague 3 ; relançable).
