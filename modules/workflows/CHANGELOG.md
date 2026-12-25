# Changelog — 16 Workflows

## 0.2.0 — 23/12/2026
Approfondissement à partir de Shelve (tables `workflow_*`, `triggers`, `work_calendars`).

- Catégories, calendriers ouvrés et jours fériés : les échéances comptent en jours ouvrés (RG07).
- Circuits versionnés : brouillon → publié → retiré ; publier une version retire la précédente (RG02).
- Étapes de 4 types (approbation, tâche, signature, information) et 6 modes d'affectation : personne, unité, poste,
  supérieur hiérarchique (unité au-dessus de celle du demandeur), demandeur, personne externe.
- Sorties conditionnelles par résultat, avec une sortie par défaut (RG08).
- Listes de contrôle obligatoires (RG09), signature avec empreinte des pièces (RG10), pièces versionnées (RG18).
- Délégations d'absence plafonnées à P06 jours et sans chaîne (RG13).
- Lien de décision externe à usage unique, jeton haché, valable P04 heures (RG14).
- Relances après P02 jours et escalade P03 jours ouvrés après l'échéance (RG15), tâche de rappel dans 12 Tâches.
- Déclencheurs sur tout événement du bus : conditions « toutes / une », exclusions, versions, journal d'exécution,
  garde-fou contre les boucles (profondeur ≤ P07) (RG16, RG17).
- Écran « Mes tâches » (`/api/v1/workflows/my-tasks`), tableau de bord à 6 indicateurs cliquables.
- Commande quotidienne `workflows_daily`.
- 21 tests.

## 0.1.0
Circuits d'approbation séquentiels, formulaire dynamique, demandes.
