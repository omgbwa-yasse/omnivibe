# Pièces détachées en stock (`maintenance_stock`)

Chaque pièce de rechange est reliée à un article du Stock (même code par défaut, ou lien choisi). À la fin d'un ordre de travail, les pièces consommées sortent du stock (mouvement « consommation »). Une sortie impossible reste bloquée avec sa raison et peut être reprise.

- Modules requis : Maintenance, Stock, Articles
- Écran : `/maintenance/parts-stock`
- Paramètres : voir `omni_manifest.yaml` (section Add-ons)

Activation : ajouter `maintenance_stock` à `OMNI_ENABLED_MODULES`, puis `manage.py migrate`.
