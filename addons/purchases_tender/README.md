# Appels d'offres fournisseurs (`purchases_tender`)

Un besoin (articles et quantités) est envoyé par email à au moins deux fournisseurs. Les offres sont saisies ligne à ligne et comparées (meilleur prix en vert, délai). L'offre retenue devient un bon de commande, et les prix fournisseurs sont mis à jour (P02). Il faut au moins P01 offres (2 par défaut) pour attribuer.

- Modules requis : Achats, Contacts
- Écran : `/purchases/tenders`
- Paramètres : voir `omni_manifest.yaml` (section Add-ons)

Activation : ajouter `purchases_tender` à `OMNI_ENABLED_MODULES`, puis `manage.py migrate`.
