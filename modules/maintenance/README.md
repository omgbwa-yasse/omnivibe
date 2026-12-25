# 35 Maintenance

Parc d'équipements, demandes d'intervention, ordres de travail correctifs, préventifs et réglementaires,
plans de maintenance (calendrier ou compteur), coûts et indicateurs (MTBF, MTTR, disponibilité).

- **Dépendance** : 12 Tâches (une tâche par opération si P08). Profondeur 1.
- **Installation** : ajouter `maintenance` à `OMNI_ENABLED_MODULES`, `python manage.py migrate`,
  puis `python manage.py maintenance_defaults` (types d'équipement et codes de défaillance ISO 14224, idempotent).
- **Configuration requise** : C01 un site actif, C02 un type d'équipement, C03 gabarits de numérotation valides.
- **Tâche planifiée** : `maintenance_generate_preventive` chaque jour à 6 h.
- **API** : `/api/v1/maintenance/…` (équipements, demandes, ordres, plans, gammes, pièces, rapports).
- **Interface** : `/maintenance` (ordres), `/maintenance/requests`, `/maintenance/equipment`.

Spécification : [docs/](docs/). Traçabilité : [docs/07-tracabilite.md](docs/07-tracabilite.md).
