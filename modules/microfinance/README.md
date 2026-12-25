# 66 Microfinance

Épargne et crédit d'un établissement de microfinance (EMF de la CEMAC, SFD de l'UMOA) : sociétaires et parts sociales, comptes à vue et à terme, caisse, instruction, comité, décaissement, remboursements, garanties, recouvrement, restructuration, provisions, écritures comptables, états réglementaires.

- **Dépendances** : module 9 Contacts ; packs `compliance_finance` (classement, provisions, TEG, usure, PAR) et `compliance_aml` (vigilance, listes, seuils espèces). La comptabilité (25) est facultative : si elle est installée, chaque opération génère son écriture.
- **Installation** : ajouter `compliance_finance,compliance_aml,microfinance` à `OMNI_ENABLED_MODULES`, puis `python manage.py migrate`.
- **Configuration requise** : contrôles C01–C05 (produit de crédit, barème, agence, guichet ; schémas comptables conseillés). Voir `docs/administration.md`.
- **Écrans** : `/apps/microfinance` (écrans génériques groupés par sous-domaine).
- **API** : `/api/v1/microfinance/…` (`docs/api.md`) et rapports `/api/v1/microfinance/reports/r01…r10`.
- **Tâches** : `microfinance_daily` (chaque nuit), `microfinance_accrue` (mensuelle).

Documentation : `docs/01-cadrage.md` … `docs/07-tracabilite.md`, `docs/utilisateur.md`, `docs/administration.md`, `docs/recette/`.
