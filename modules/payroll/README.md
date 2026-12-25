# Module 32 — Paie (`payroll`)

Moteur de paie **générique** : rubriques, assiettes, constantes et barèmes datés et sourcés, formules déclaratives sûres, calcul explicable ligne à ligne, contrôles, validation avec séparation des tâches, clôture sans trou avec empreinte, rappels, solde de tout compte, déclarations, rapports. Aucune règle nationale dans le code : elles viennent du pack paie du pays.

- Dépendances : Dossiers RH (31), Présences et congés (33) ; Planning d'équipes (78) lu s'il est présent. Add-on obligatoire : pack du pays (`addons/payroll_cm` pour le Cameroun, valeurs marquées VERIFY).
- Installation : ajouter `payroll,payroll_cm` à `OMNI_ENABLED_MODULES`, `python manage.py migrate`, `python manage.py payroll_defaults`.
- Configuration requise : C01–C05 (pack, profil, numérotation, immatriculation de l'employeur, valeurs datées).
- API : `/api/v1/payroll/…` (`api/urls.py`) ; écrans : `/payroll`.
- Événements émis : `payroll.calculated`, `payroll.validated`, `payroll.closed`, `payroll.alert` ; consommé : `hr.exit_confirmed`.
- Interface publique : `interface.py` (bulletins clos, journal, nets à payer) pour les add-ons comptabilité, virements, portail.
- Docs : `docs/01-cadrage.md` à `docs/07-tracabilite.md`, `docs/administration.md`, `docs/utilisateur.md`.
- Tests : `python -m pytest modules/payroll` (24 tests).
