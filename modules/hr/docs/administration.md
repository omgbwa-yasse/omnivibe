# Dossiers RH — Guide d'administration

## Ordre de configuration recommandé

1. Activer le module puis lancer les valeurs par défaut (Configuration → « Installer les valeurs par défaut »). Le pack pays de l'entité fournit types de contrat, règles d'essai et de préavis, motifs, types de documents.
2. Vérifier l'état de configuration (C01–C06).
3. Créer les familles d'emplois et les emplois (code CITP si P20).
4. Saisir la convention collective et sa grille (catégories, échelons, minimums datés).
5. Régler la numérotation (P01, P02) **avant** le premier employé : elle se verrouille ensuite.
6. Régler les alertes (P03–P05), les approbations (P10, P11), les règles de données personnelles (P17, P18).
7. Attribuer les postes : chargé RH, responsable RH, manager, directeur, administrateur RH. Déléguer des unités aux chargés RH (périmètres).

## Configurations types

| Taille | Conseils |
|--------|----------|
| < 20 salariés | P10 = non, P11 vide : un seul responsable RH valide tout |
| 20–500 | valeurs par défaut |
| > 500, plusieurs entités | périmètres par unité, P22 = block, mouvements inter-entités approuvés |

## Points de vigilance

- Les valeurs légales du pack Cameroun sont **à faire valider** par un juriste.
- La séparation des tâches (avenant, sortie) impose au moins deux personnes habilitées.
- Le registre figé est immuable : contrôle d'intégrité via « Vérifier le registre ».

Liste complète des paramètres : `03-configuration.md`.
