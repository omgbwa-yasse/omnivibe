# 34 Recrutement

Recrutement de bout en bout : demande, offre, candidats, pipeline, entretiens, évaluation du jury, proposition, embauche, vivier, conformité des données personnelles.

- **Dépendances** : 31 Dossiers RH (emplois, salariés, `interface.hire_candidate`). Facultatif : 5 Notifications (événement `recruitment.alert`), 121 Documents (PDF).
- **Installation** : ajouter `recruitment` à `OMNI_ENABLED_MODULES`, `python manage.py migrate`, puis `python manage.py recruitment_defaults` (ou le bouton de l'écran Configuration).
- **Configuration requise** : C01 pipeline valide, C02 numérotation, C03 un chargé de recrutement (bloquants) ; C04 approbateur des propositions, C05 modèles relus, C06 sources (non bloquants).
- **Tâche planifiée** : `python manage.py recruitment_daily` chaque jour à 6 h.
- **Interface** : `/recruitment` (accueil, demandes, offres, candidats, rapports, configuration).
- **Événements émis** : `recruitment.requisition_decided`, `recruitment.opening_published`, `recruitment.application_moved`, `recruitment.hired`, `recruitment.alert`.
- **Tests** : `pytest modules/recruitment` (14 tests).

Documents : `docs/01-cadrage.md` à `docs/07-manifeste.md`, `docs/administration.md`, `docs/utilisateur.md`.
