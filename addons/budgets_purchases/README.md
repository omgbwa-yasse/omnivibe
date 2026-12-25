# Engagements budgétaires des achats (`budgets_purchases`)

La confirmation d'un bon de commande engage le budget (601 marchandises, 605 services), la réception le consomme et l'annulation le libère. En mode bloquant, la confirmation est refusée si le budget est insuffisant.

- Modules requis : Budgets, Achats
- Écran : `/budgets/purchases`
- Paramètres : voir `omni_manifest.yaml` (section Add-ons)

Activation : ajouter `budgets_purchases` à `OMNI_ENABLED_MODULES`, puis `manage.py migrate`.
