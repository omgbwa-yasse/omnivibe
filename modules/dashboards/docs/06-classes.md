# 37 Tableaux de bord — Classes

```mermaid
classDiagram
  class Indicator { <<registre>> code; module; label; permission; unit; direction; domain; shapes; compute() }
  class Dashboard { UUID id; entity; owner; name; code; visibility; unit; is_entity_default; archived_at }
  class Widget { UUID id; dashboard; indicator; title; shape; period; width; order; target; warn_at; alert_at }
  class DashboardPreference { user; entity; dashboard }
  class Snapshot { entity; indicator; day; value }
  class IndicatorAlert { UUID id; entity; owner; indicator; operator; threshold; recipients; is_active; triggered; last_value; last_checked_at; last_triggered_at }
  Dashboard "1" --> "*" Widget
  Widget ..> Indicator
  Snapshot ..> Indicator
  IndicatorAlert ..> Indicator
  DashboardPreference --> Dashboard
```

| Classe | Champ | Type | Obl. | Contraintes | Description |
|--------|-------|------|------|-------------|-------------|
| Dashboard | name | texte 120 | Oui | — | Nom |
| Dashboard | code | texte 50 | Non | unique (entité, code) si non vide | Tableaux livrés (F10) |
| Dashboard | owner | User | Oui | — | Propriétaire |
| Dashboard | visibility | private/unit/entity | Oui | unit ⇒ unit renseignée | Partage |
| Dashboard | is_entity_default | booléen | Oui | un seul par entité | F06 |
| Dashboard | archived_at | date-heure | Non | — | RG08 |
| Widget | indicator | texte 100 | Oui | code du registre | |
| Widget | shape | kpi/trend/bar/line/table | Oui | ∈ Indicator.shapes | RG02 |
| Widget | period | today/7d/30d/month/quarter/year | Oui | — | |
| Widget | width | entier | Oui | 1–4 | colonnes |
| Widget | target, warn_at, alert_at | décimal | Non | — | RG04 |
| DashboardPreference | (user, entity) | | | unique | tableau par défaut personnel |
| Snapshot | (entity, indicator, day) | | | unique | valeur décimale |
| IndicatorAlert | operator | gt/gte/lt/lte | Oui | — | |
| IndicatorAlert | recipients | M2M User | Oui | ≥ 1 | |

Aucun champ sensible : les valeurs sont agrégées.
