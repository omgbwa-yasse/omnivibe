# Projets en analytique (`analytic_projects`)

Chaque projet devient une section de l'axe « Projets », créé au besoin. Les écritures des factures et commandes nées d'un projet (origine « projects:<id> », par exemple les temps passés facturés) y sont affectées d'office. Le tableau montre, par projet, le budget, les produits, les charges, les dépenses directes et la marge.

- Modules requis : Analytique, Projets, Comptabilité
- Écran : `/analytic/projects`
- Paramètres : voir `omni_manifest.yaml` (section Add-ons)

Activation : ajouter `analytic_projects` à `OMNI_ENABLED_MODULES`, puis `manage.py migrate`.
