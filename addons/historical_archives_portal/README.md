# Add-on Portail des archives historiques (module 136)

Portail public de recherche et espace lecteur, sous `/portail/<entité>` (Next.js) et `/api/portal/<entité>/…`.
Il est fermé par défaut : activer `portal.enabled` (P40) pour chaque entité.

- Back-office : comptes, demandes, pages, actualités, mises en avant, journal des recherches.
- Règles : RG40–RG52 (voir `docs/02-fonctionnalites.md`). Paramètres : P40–P49.
- Tests : `OMNI_ENABLED_MODULES=historical_archives_portal python -m pytest addons/historical_archives_portal -q` (17 tests).
- Démo : `python manage.py seed_culture_agri_demo --entity <id>` ouvre le portail et crée 4 comptes lecteurs et des demandes.
