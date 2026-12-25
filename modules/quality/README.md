# 38 Qualité

Système de management de la qualité selon l'ISO 9001:2015 : cartographie des processus et pilotes, objectifs
qualité mesurés, non-conformités et réclamations clients avec analyse des causes, actions correctives, préventives
et d'amélioration, vérification de leur efficacité (séparation des tâches), revues de direction aux éléments
d'entrée calculés.

- **Dépendances** : aucune (noyau). Facultatif : 12 Tâches (P05). Publie des indicateurs pour 37 Tableaux de bord.
- **Installation** : ajouter `quality` à `OMNI_ENABLED_MODULES`, `python manage.py migrate`,
  puis `python manage.py quality_defaults --entity <id>`.
- **Configuration requise** : C01 une catégorie active, C02 gabarits valides ; C03 pilotes, C04 vérificateur (non bloquants).
- **Tâche planifiée** : `quality_daily` à 7 h (relance des actions en retard).
- **Interface publique** : `modules.quality.services.nonconformities.create_nonconformity` (utilisée par 118 Audit interne).
- **API** : `/api/v1/quality/nonconformities`, `actions`, `processes`, `objectives`, `reviews`, `references`,
  `reports/{nonconformities|actions|objectives|complaints}`.
- **Interface** : `/quality`, `/quality/nc/<id>`, `/quality/actions`, `/quality/processes`, `/quality/reviews`.

Exclu et délégué : audits internes (118), maîtrise documentaire (14 / add-on `quality_documents`), évaluation des
fournisseurs (add-on `quality_suppliers`).

Spécification : [docs/](docs/). Traçabilité : [docs/07-tracabilite.md](docs/07-tracabilite.md).
