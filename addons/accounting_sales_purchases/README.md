# Add-on — Écritures des ventes et achats (`accounting_sales_purchases`)

Parents : **17 Ventes**, **Achats**, **Comptabilité** (configurée : C01–C03). Statut : facultatif.

- **Ce qu'il fait** : facture validée → écriture au journal des ventes (client / produits / TVA collectée) ; avoir → écriture inverse au prorata de la facture d'origine ; annulation → contre-passation ; réception d'achat → écriture au journal des achats sur l'écart reçu, au prix de la commande. Idempotent : un document n'est jamais passé deux fois.
- **Réglages** : P01–P07 (comptes client, produits marchandises et services, TVA collectée, fournisseur, achats marchandises et services), modifiables par `accounting.admin`. À défaut, comptes du pack pays (`country_packs/<cc>/finance.py`, clé `accounting_sales_purchases`).
- **API** : `GET accounting_sales_purchases/postings?entity=`, `POST accounting_sales_purchases/postings/<id>/retry`.
- **Écran** : `/accounting/postings` (bouton « Écritures automatiques » de la Comptabilité).
- **Commande** : `python manage.py accounting_post_documents` (rattrapage et relance).
- Événement ajouté au module Ventes : `invoice.cancelled`.
- **Démo** : `python manage.py seed_wave3_demo` (remplit les quatre écrans de la vague 3 ; relançable).
