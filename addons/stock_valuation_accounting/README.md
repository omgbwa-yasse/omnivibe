# Valorisation comptable du stock (`stock_valuation_accounting`)

Inventaire permanent SYSCOHADA : une entrée est passée au débit du 31 contre le 6031, une sortie à l'inverse, au coût moyen pondéré. Les transferts entre magasins ne passent pas d'écriture. Un mouvement non passé (compte absent, exercice fermé) reste bloqué et peut être repris.

- Modules requis : Stock, Comptabilité
- Écran : `/accounting/stock`
- Paramètres : voir `omni_manifest.yaml` (section Add-ons)
- Le pack Cameroun ajoute les comptes 603 et 6031.

Activation : ajouter `stock_valuation_accounting` à `OMNI_ENABLED_MODULES`, puis `manage.py migrate`.
