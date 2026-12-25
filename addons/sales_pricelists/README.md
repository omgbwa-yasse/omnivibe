# Listes de prix (`sales_pricelists`)

Une liste de prix par client (ou la liste par défaut) fixe le prix d'un article et des remises par volume (à partir de N unités). Elle s'applique aux nouvelles lignes de vente créées au prix du catalogue ; un prix saisi à la main est gardé. Une ligne sur un article l'emporte sur une ligne « tous les articles ».

- Modules requis : Ventes, Articles, Contacts
- Écran : `/sales/pricelists`
- Paramètres : voir `omni_manifest.yaml` (section Add-ons)

Activation : ajouter `sales_pricelists` à `OMNI_ENABLED_MODULES`, puis `manage.py migrate`.
