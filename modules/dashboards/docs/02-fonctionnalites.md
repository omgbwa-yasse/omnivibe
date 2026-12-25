# 37 Tableaux de bord — Fonctionnalités

## Arbre
| Code | Fonctionnalité | Priorité |
|------|----------------|----------|
| F01 | Catalogue des indicateurs visibles | Doit — MVP |
| F02 | Créer, renommer, archiver un tableau | Doit — MVP |
| F03 | Ajouter, modifier, ordonner, retirer un widget | Doit — MVP |
| F04 | Afficher un tableau (valeurs, tendance, objectif, seuil) | Doit — MVP |
| F05 | Partager un tableau (entité ou unité) et le copier | Doit — MVP |
| F06 | Tableau par défaut (personnel, puis partagé) | Doit — MVP |
| F07 | Instantanés quotidiens et tendance | Doit — MVP |
| F08 | Alertes de seuil | Devrait — MVP |
| F09 | Export CSV d'un widget | Devrait — MVP |
| F10 | Tableaux livrés par défaut | Devrait — MVP |

## Fiches

### F01 — Catalogue
**Acteurs** : tout utilisateur. **Déroulement** : l'utilisateur ouvre « Ajouter un widget » ; le catalogue liste les indicateurs des modules installés dont il a le droit requis (`Indicator.permission`) dans l'entité. **Règles** : RG01. **Critère** : étant donné un employé sans `helpdesk.report`, quand il ouvre le catalogue, alors les indicateurs du Helpdesk n'y figurent pas.

### F02 — Tableaux
**Acteurs** : tout utilisateur avec `dashboards.use`. Nom obligatoire (120 caractères). Archivage = retiré des listes, restaurable. Un tableau partagé n'est modifiable que par son propriétaire ou un détenteur de `dashboards.manage_shared` (RG03). **Critère** : quand Bruno tente de renommer le tableau partagé d'Alice, alors c'est refusé (403).

### F03 — Widgets
Champs : indicateur, titre (facultatif), forme (`kpi`, `trend`, `bar`, `line`, `table`), période (`today`, `7d`, `30d`, `month`, `quarter`, `year`), largeur 1 à 4, ordre, cible, seuil d'alerte visuelle (`warn_at`, `alert_at`). **RG02** : un indicateur inconnu ou une forme non supportée par l'indicateur est refusé (422). Maximum P01 widgets par tableau (RG05).

### F04 — Affichage
Chaque widget est calculé à l'affichage **avec les droits du lecteur** (RG01). Si le lecteur n'a pas le droit, le widget affiche « Accès restreint » au lieu de la valeur. Une erreur d'un module n'empêche pas d'afficher les autres widgets (RG06). La tendance compare à l'instantané de début de période (F07). La couleur : vert si l'objectif est atteint selon le sens de l'indicateur, orange au-delà de `warn_at`, rouge au-delà de `alert_at` (RG04).

### F05 — Partage et copie
Visibilité : `private`, `unit` (une unité et ses sous-unités), `entity`. Partager exige `dashboards.share`. Copier un tableau visible crée un tableau privé identique.

### F06 — Tableau par défaut
L'ouverture de `/dashboards` affiche : le tableau marqué par défaut par l'utilisateur ; sinon le tableau partagé marqué « par défaut de l'entité » ; sinon le premier tableau ; sinon une invitation à créer.

### F07 — Instantanés
Tâche quotidienne P02 : pour chaque entité et chaque indicateur utilisé dans un widget ou une alerte, enregistre la valeur du jour (calcul système, sans droits utilisateur ; les instantanés ne sont lus que par un utilisateur ayant le droit de l'indicateur). Conservation P03 jours.

### F08 — Alertes
Un détenteur du droit de l'indicateur et de `dashboards.alerts` définit : indicateur, opérateur (`>`, `>=`, `<`, `<=`), valeur, destinataires (lui-même par défaut). La tâche quotidienne évalue ; au passage de faux à vrai, événement `dashboards.alert_triggered` (N01) ; pas de répétition tant que la condition reste vraie (RG07).

### F09 — Export CSV
Les lignes d'un widget (table ou série) en CSV, sous les mêmes droits.

### F10 — Défauts
`dashboards_defaults --entity` crée un tableau partagé « Direction » avec un widget par indicateur de type `kpi` disponible (au plus P01). Idempotent par code.

## Règles de gestion
| Code | Règle | Paramètre |
|------|-------|-----------|
| RG01 | Valeur calculée sous les droits du lecteur ; sans droit, pas de valeur | — |
| RG02 | Indicateur et forme valides | — |
| RG03 | Modifier un tableau : propriétaire, ou `manage_shared` s'il est partagé | — |
| RG04 | Couleur selon cible, sens (`up`/`down`) et seuils | — |
| RG05 | Au plus P01 widgets par tableau | P01 |
| RG06 | Une erreur de calcul isole le widget (statut `error`) | — |
| RG07 | Alerte notifiée au franchissement seulement | — |
| RG08 | Un tableau archivé n'est plus affiché par défaut | — |

## Notifications
| Code | Événement | Destinataires | Canaux |
|------|-----------|---------------|--------|
| N01 | dashboards.alert_triggered | Destinataires de l'alerte | In-app, email (module 8) |

## Rapports
Le module est lui-même le rapport ; R01 = usage (nombre de tableaux, widgets, alertes actives) pour l'administrateur.

## Droits par défaut
| Action | Employé | Responsable | Administrateur |
|--------|---------|-------------|----------------|
| `dashboards.use` (tableaux personnels) | ✓ | ✓ | ✓ |
| `dashboards.share` | — | ✓ | ✓ |
| `dashboards.manage_shared` | — | — | ✓ |
| `dashboards.alerts` | — | ✓ | ✓ |
| `dashboards.admin` | — | — | ✓ |
