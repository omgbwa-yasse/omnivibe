# Module 78 — Planning d'équipes (`shifts`)

Rôle : construire, contrôler et publier les plannings de quarts d'une unité (types de quart, postes, équipes, cycles de rotation, besoins), avec échanges entre employés, rapports de couverture et d'heures, export iCalendar et CSV.

- Dépendance : Dossiers RH (31). Présences et congés (33) et Formation (129) sont lus s'ils sont présents (absences approuvées RG09, qualifications RG11), par leur `interface.py`.
- Installation : ajouter `shifts` à `OMNI_ENABLED_MODULES`, `python manage.py migrate`, puis `python manage.py shifts_defaults`.
- Configuration requise : C01 (au moins un type de quart actif).
- API : `/api/v1/shifts/…` (voir `api/urls.py`) ; écrans : `/shifts`.
- Événements émis : `shifts.published`, `shifts.changed`, `shifts.locked`, `shifts.swapped`, `shifts.alert` ; consommés : `hr.exit_confirmed`, `hr.contract_suspended`.
- Docs : `docs/01-cadrage.md` à `docs/07-tracabilite.md`, `docs/administration.md`, `docs/utilisateur.md`.
- Tests : `python -m pytest modules/shifts` (15 tests).
