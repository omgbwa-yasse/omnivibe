# Planning d'équipes — guide d'administration

## Ordre de configuration recommandé

1. Activer le module (`OMNI_ENABLED_MODULES` contient `shifts`) ; il requiert Dossiers RH (31).
2. **Configuration → Installer les valeurs par défaut** : types de quart J, M, AM, N, AST et cycles 3X8, 2X12, 5-2 (sans doublon, relançable).
3. Ajuster les types de quart (horaires, pause, couleur) et archiver ceux qui ne servent pas.
4. Créer les **postes de travail** par unité (qualification éventuelle), puis les **besoins** (poste × quart × jour × effectif) : ils alimentent le rapport de couverture.
5. Créer les **équipes** et leurs membres, avec un décalage dans le cycle pour faire tourner les équipes.
6. Régler les paramètres P01–P12 (voir `03-configuration.md`), surtout les règles de repos et de durée.
7. Attribuer les postes : chef d'équipe, planificateur (périmètre unité), responsable RH (entité), administrateur du planning.

## Règles et pack pays

Les valeurs du pack Cameroun (40 h par semaine, 24 h de repos hebdomadaire, nuit de 22 h à 6 h, 11 h de repos quotidien, maxima de 10 h par jour et 48 h par semaine) sont marquées **à vérifier** par un juriste. Avec P10 = non, les dépassements deviennent des avertissements au lieu de bloquer la publication.

## Configurations types

- **Petite structure (un service)** : un planning de 7 jours par semaine, saisie manuelle ou copie de semaine, P10 = oui.
- **Établissement en 3×8 (santé, sécurité, industrie)** : équipes A/B/C avec décalages 0, 2, 4 sur le cycle 3X8, génération mensuelle, verrouillage mensuel par les RH pour la paie.

## Exploitation

- Tâche quotidienne `python manage.py shifts_daily` (6 h) : rappel des plannings non publiés (P02).
- `python manage.py shifts_defaults` : valeurs par défaut pour toutes les entités.
- Le verrouillage émet `shifts.locked` avec les heures par employé ; la Paie (32) s'y abonnera.
