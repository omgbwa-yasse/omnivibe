# 147 Bureau

Vos documents personnels dans Omni : rangez-les en dossiers, partagez-les et modifiez-les à plusieurs en même temps. Chaque document garde ses versions, ses commentaires et son fichier d'origine.

- Écran : `/office`. API : `/api/v1/office/…`
- Dépendances : aucune. Éditeurs, en add-ons : `office_notes`, `office_word`, `office_sheets`, `office_slides`. `office_workplaces` ouvre les documents des Espaces de travail. `office_archives` les classe dans l'Archivage en PDF/A ou TIFF.
- Tâche planifiée : `python manage.py office_daily` (chaque nuit).
- Tests : `python -m pytest modules/office addons/office_word addons/office_sheets addons/office_slides addons/office_workplaces addons/office_archives --nomigrations -q`, et `npm run test:office` dans `frontend`.

Documentation : `docs/`, à commencer par `utilisateur.md` et `administration.md`.
