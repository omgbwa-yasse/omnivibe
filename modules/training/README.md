# Module 129 — Formation et compétences (`training`)

Référentiel de compétences et profils par emploi, écarts et matrice de polyvalence, besoins et plan annuel budgété, catalogue, sessions avec émargement par demi-journée et liste d'attente, clôture (réussite, habilitations, attestations numérotées avec empreinte), évaluations à chaud et à froid, habilitations à échéance avec recyclage automatique, plans de développement individuels, rapports ISO 30414.

- Dépendance : Dossiers RH (31). Lu par : Planning d'équipes (78, règle RG11 bloquante pour les habilitations « bloquantes »), SST (128).
- Installation : ajouter `training` à `OMNI_ENABLED_MODULES`, `python manage.py migrate`, `python manage.py training_defaults` ; planifier `training_daily`.
- Configuration requise : C01 (échelle), C02 (numérotation), C04 (responsable formation).
- API : `/api/v1/training/…` (`api/urls.py`) ; écrans : `/training`.
- Docs : `docs/01-cadrage.md` à `docs/07-tracabilite.md`, `docs/administration.md`, `docs/utilisateur.md`.
- Tests : `python -m pytest modules/training` (16 tests).
