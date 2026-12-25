# 16 Workflows

Moteur de circuits d'approbation d'Omni : un administrateur dessine un circuit (formulaire, étapes, sorties), les
agents déposent des demandes, chaque étape est confiée à une personne, une unité, un poste ou au supérieur du
demandeur, avec échéances en jours ouvrés, relances, escalades, délégations, signatures et liens externes. Des
déclencheurs démarrent un circuit ou créent une tâche quand un événement se produit ailleurs dans Omni.

- Dépend de : 12 Tâches.
- Écrans : `/apps/workflows`. API : `/api/v1/workflows/...` (voir `docs/api.md`).
- Tâche planifiée : `python manage.py workflows_daily` (chaque nuit).
- Tests : `OMNI_ENABLED_MODULES=tasks,workflows python -m pytest modules/workflows -q`.

Documentation : `docs/01-cadrage.md` (périmètre), `docs/02-fonctionnalites-v02.md` (règles de la v0.2),
`docs/03-configuration.md`, `docs/administration.md`, `docs/utilisateur.md`, `docs/recette/`.
