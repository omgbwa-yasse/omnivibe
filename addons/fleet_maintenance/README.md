# Entretien des véhicules en maintenance (`fleet_maintenance`)

Quand un entretien périodique arrive à échéance, un ordre de travail préventif est créé (un seul à la fois par entretien). Sa validation enregistre l'entretien dans la Flotte : kilométrage, prochaine échéance, et dépense de réparation au coût des pièces et de la main-d'œuvre. Son annulation libère l'entretien.

- Modules requis : Flotte, Maintenance
- Écran : `/fleet/maintenance`
- Paramètres : voir `omni_manifest.yaml` (section Add-ons)

Activation : ajouter `fleet_maintenance` à `OMNI_ENABLED_MODULES`, puis `manage.py migrate`.
