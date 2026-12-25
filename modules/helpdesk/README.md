# 134 Helpdesk interne et parc informatique

Tickets d'assistance (incidents et demandes) avec priorité impact × urgence et délais de service (SLA),
parc informatique (matériel, attributions, réparations, réforme) et licences logicielles (postes achetés / utilisés,
échéances), inspiré d'ITIL 4 et de l'ISO/IEC 19770-1.

- **Dépendances** : noyau seulement ; 12 Tâches facultatif (P07 crée une tâche par ticket attribué).
- **Installation** : ajouter `helpdesk` à `OMNI_ENABLED_MODULES`, `python manage.py migrate`,
  puis `python manage.py helpdesk_defaults --entity <id>` (catégories, règles SLA, types de matériel ; idempotent).
- **Configuration requise** : C01 une catégorie active, C02 une règle SLA, C03 gabarits valides ; C04 (non bloquant)
  chaque catégorie a une équipe.
- **Tâche planifiée** : `helpdesk_daily` à 2 h (clôture automatique P03, alertes d'expiration des licences P06).
- **API** : `/api/v1/helpdesk/tickets`, `assets`, `licenses`, `references`, `reports/{backlog|sla|licenses}`.
- **Interface** : `/helpdesk` (tickets), `/helpdesk/tickets/<id>`, `/helpdesk/assets`, `/helpdesk/licenses`.
- **Donnée sensible** : `License.license_key`, visible seulement avec `helpdesk.manage_licenses`.

Spécification : [docs/](docs/). Traçabilité : [docs/07-tracabilite.md](docs/07-tracabilite.md).
