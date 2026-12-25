# Organigramme visuel (`hr_org_chart`)

L'organigramme de l'entité est dessiné en arbre à partir des unités, des postes et de leurs titulaires : poste de tête en premier (mots de P02), intérims et postes vacants signalés, effectifs par branche, recherche d'une personne. Il est en lecture seule et visible par tout le personnel si P01 ; la structure se modifie dans Organisations.

- Modules requis : RH (Organisations)
- Écran : `/hr/org-chart`
- Paramètres : voir `omni_manifest.yaml` (section Add-ons)

Activation : ajouter `hr_org_chart` à `OMNI_ENABLED_MODULES`, puis `manage.py migrate`.
