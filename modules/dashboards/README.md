# 37 Tableaux de bord

Tableaux de bord personnels et partagés, composés de widgets (chiffre, tendance, barres, courbe, tableau) qui
affichent les **indicateurs publiés par les autres modules**, avec objectifs, seuils colorés, historique quotidien
et alertes de seuil. Chaque valeur est calculée avec les droits de celui qui regarde.

- **Dépendances** : aucune (noyau). Les indicateurs viennent du registre `omni/indicators.py` ; 35 Maintenance et
  134 Helpdesk en publient déjà.
- **Installation** : ajouter `dashboards` à `OMNI_ENABLED_MODULES`, `python manage.py migrate`,
  puis `python manage.py dashboards_defaults --entity <id>`.
- **Tâche planifiée** : `dashboards_daily` à 2 h 30 (instantanés, alertes, purge).
- **API** : `/api/v1/dashboards/indicators`, `boards`, `widgets`, `alerts`, `home`, `reports/usage`.
- **Interface** : `/dashboards`, `/dashboards/<id>`, `/dashboards/alerts`.

Spécification : [docs/](docs/). Traçabilité : [docs/07-tracabilite.md](docs/07-tracabilite.md).
