# 31 Dossiers RH (`hr`)

Dossier de l'employé de l'embauche à la sortie : identité, contrats et avenants, carrière, documents, check-lists, registre du personnel, rapports.

- **Dépendances** : noyau uniquement. Utilise s'ils sont installés : 5 Notifications, 12 Tâches, 121 Documents (PDF), 34 Recrutement (événement `recruitment.hired`).
- **Installation** : ajouter `hr` à `OMNI_ENABLED_MODULES`, puis `python manage.py migrate` et `python manage.py hr_defaults --entity <code>`.
- **Configuration requise** : contrôles C01–C04 (voir `docs/03-configuration.md`).
- **Tâches planifiées** : `hr_daily` (05:15), `hr_propose_steps` (mensuel), `hr_anonymize` (hebdomadaire).
- **API** : `/api/v1/hr/…` (schéma OpenAPI).
- **Tests** : `python -m pytest modules/hr`.

Documentation : `docs/` (cadrage, référentiel, fonctionnalités, configuration, activités, états, classes, traçabilité, administration, utilisateur).
