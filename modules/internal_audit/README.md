# 118 Audit interne (`internal_audit`)

Plan d'audit fondé sur les risques, missions (programme de travail, constats, rapport provisoire puis définitif), réponses de la direction, plans d'action jusqu'à leur vérification, et non-conformités dans le module Qualité. Conforme aux Normes internationales d'audit interne (IIA 2024) et à l'ISO 19011.

- **Dépendances** : noyau seulement. Le module **Qualité (38)** est facultatif ; s'il est actif, un constat ouvre une non-conformité.
- **Installation** : ajouter `internal_audit` à `OMNI_ENABLED_MODULES`, puis lancer `migrate` et `internal_audit_defaults`. Planifier `internal_audit_daily`.
- **Configuration** : [docs/03-configuration.md](docs/03-configuration.md) et [docs/administration.md](docs/administration.md).
- **Utilisation** : [docs/utilisateur.md](docs/utilisateur.md).
- **API** : `/api/v1/internal-audit/…` ([docs/07-tracabilite.md](docs/07-tracabilite.md)).
- **Événements** : `internal_audit.audit_planned`, `audit_started`, `report_drafted`, `report_issued`, `audit_closed`, `audit_cancelled`, `action_implemented`, `action_reminder`, `action_overdue`, `response_overdue`.
- **Écrans** : `/internal-audit` (missions), `/internal-audit/{id}` (fiche), `/internal-audit/follow-up` (plans d'action), `/internal-audit/plan` (plan et univers), `/internal-audit/settings` (référentiels).

Le module 6 « audit » est le journal technique du noyau ; il est distinct de ce module.
