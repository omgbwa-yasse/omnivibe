# Guide d'administration — 38 Qualité

## Ordre de configuration
1. Activer le module, `python manage.py migrate`, puis `python manage.py quality_defaults --entity <id>` :
   8 catégories de non-conformité (avec gravité par défaut) et 6 processus types, sans pilote.
2. Onglet **Processus et objectifs** : adapter la cartographie, donner un **pilote** à chaque processus (C03) ; il
   reçoit les non-conformités de son processus. Rattacher le processus à une unité pour la visibilité par unité.
3. Fixer les objectifs qualité de chaque processus (cible, sens, fréquence).
4. Droits : `quality.declare` à tous ; `view` (entité ou unité) aux encadrants ; `handle` aux pilotes ;
   `manage`, `verify`, `review`, `report`, `admin` au responsable qualité ; `verify` à au moins une autre personne
   (C04 — le responsable d'une action ne peut jamais la vérifier lui-même) ; `review` et `report` à la direction.
5. Programmer `quality_daily` chaque matin (relance des actions en retard).

## Paramètres
| Code | Clé | Défaut | Effet |
|------|-----|--------|-------|
| P01 | `numbering.nc_pattern` | `NC-{YYYY}-{SEQ:4}` | Numéro des non-conformités (annuel, sans trou) |
| P02 | `numbering.action_pattern` | `AC-{YYYY}-{SEQ:4}` | Numéro des actions |
| P03 | `analysis.required_from` | `major` | Gravité à partir de laquelle la cause racine est obligatoire avant le plan d'actions |
| P04 | `action.default_days` | 30 | Échéance par défaut d'une action |
| P05 | `action.create_task` | Non | Une tâche (module 12) par action, terminée avec elle |
| P06 | `nc.close_minor_without_action` | Oui | Une NC mineure peut être close par sa seule correction |
| P07 | `action.reminder_every_days` | 7 | Fréquence des relances des actions en retard |

## Contrôles
C01 (bloquant) une catégorie active · C02 (bloquant) gabarits valides · C03 chaque processus a un pilote ·
C04 au moins un vérificateur.

## Configurations types
- **Petite structure** : un responsable qualité (tous droits) et un vérificateur (direction) ; P03 = `critical`.
- **Structure certifiée ISO 9001** : P03 = `minor` (toute NC analysée), P05 = oui, P06 = non.

## Intégrations
- **118 Audit interne** : appelle `modules.quality.services.nonconformities.create_nonconformity(source="audit",
  source_ref=<constat>)`.
- **37 Tableaux de bord** : 7 indicateurs publiés (voir [07-tracabilite.md](07-tracabilite.md)).
- **122 Recherche** : numéros et intitulés des NC et actions.
