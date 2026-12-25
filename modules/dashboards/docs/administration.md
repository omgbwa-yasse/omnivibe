# Guide d'administration — 37 Tableaux de bord

## Mise en route
1. Activer le module et lancer `python manage.py dashboards_defaults --entity <id> [--owner <identifiant>]` :
   un tableau « Direction » partagé à l'entité, ouvert par défaut, avec un widget par indicateur disponible.
2. Programmer `dashboards_daily` chaque nuit (2 h 30) : instantanés, alertes, purge.
3. Donner les droits : `dashboards.use` à tous ; `share` et `alerts` aux responsables ; `manage_shared` et `admin`
   à l'administrateur. Pour voir un indicateur, il faut **aussi** le droit de rapport du module qui le publie,
   accordé sur toute l'entité (par ex. `helpdesk.report`).

## Paramètres
| Code | Clé | Défaut | Effet |
|------|-----|--------|-------|
| P01 | `widgets.max_per_dashboard` | 24 | Nombre maximal de widgets par tableau |
| P02 | `snapshots.enabled` | Oui | Instantané quotidien (nécessaire aux tendances des stocks et aux courbes) |
| P03 | `snapshots.retention_days` | 730 | Durée de conservation des instantanés |
| P04 | `alerts.enabled` | Oui | Évaluation nocturne des alertes |

## Contrôles
C01 (non bloquant) : au moins un indicateur publié. C02 (non bloquant) : un tableau partagé par défaut.

## Ajouter un indicateur depuis un module
Dans le module, un fichier `indicators.py` déclare des `omni.indicators.Indicator` (code, libellé, droit, fonction
de calcul, unité, sens, formes, stock ou flux) et les enregistre dans `AppConfig.ready()`. Voir
[03-configuration.md](03-configuration.md).

## Rapport d'usage
`GET /api/v1/dashboards/reports/usage?entity=<id>` (droit `dashboards.admin`) : tableaux, partagés, archivés,
widgets, alertes actives, indicateurs.
