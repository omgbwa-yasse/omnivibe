# 37 Tableaux de bord — Cadrage

| # | Information | Décision |
|---|-------------|----------|
| 1 | Module | 37 Tableaux de bord (catégorie Opérations) |
| 2 | Type | Module transversal : il n'a pas de données métier propres, il affiche les **indicateurs** publiés par les autres modules |
| 3 | Problème résolu | Chaque module a ses rapports, mais personne n'a une vue d'ensemble. Objectifs : un directeur voit sur une page ses indicateurs clés, leur tendance et leurs écarts à l'objectif ; il est alerté quand un seuil est franchi |
| 4 | Utilisateurs | Tout employé (tableau personnel), responsables (tableaux partagés à l'entité ou à une unité), administrateur du module (tableaux par défaut, alertes) |
| 5 | Modules requis | Aucun (noyau seulement). Les indicateurs viennent des modules installés ; sans eux, le catalogue est vide |
| 6 | Add-ons | Facultatifs : `dashboards_export` (PDF / envoi programmé), `dashboards_studio` (indicateurs définis sans code via Omni Studio) |
| 7 | Contraintes | Un indicateur ne révèle jamais une donnée que l'utilisateur ne peut pas voir : le calcul passe par les droits de **celui qui regarde**, pas de celui qui a créé le tableau |
| 8 | MVP | Registre d'indicateurs, tableaux, widgets (chiffre, tendance, barres, courbe, tableau), périodes, objectifs et seuils, historique quotidien, alertes de seuil, tableaux par défaut. Hors MVP : glisser-déposer libre, export PDF programmé, indicateurs sans code |
| 9 | Volumes | 10 à 50 indicateurs par entité, 1 à 20 tableaux par utilisateur, 1 instantané par indicateur et par jour |

**Hypothèses** : les modules publient leurs indicateurs par un registre en mémoire (`omni/indicators.py`), comme la recherche globale (122). Le module 37 ne lit jamais les tables d'un autre module.

**Points ouverts** : indicateurs inter-entités (consolidation de groupe) — reportés à l'add-on Consolidation.
