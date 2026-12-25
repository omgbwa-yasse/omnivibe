# 37 Tableaux de bord — Configuration

## Paramètres
| Code | Clé | Type | Défaut | Portée | Validation | Effet |
|------|-----|------|--------|--------|------------|-------|
| P01 | `widgets.max_per_dashboard` | Entier | 24 | Entité | 1–60 | RG05 |
| P02 | `snapshots.enabled` | Booléen | Oui | Entité | — | F07 |
| P03 | `snapshots.retention_days` | Entier | 730 | Entité | 30–3650 | Purge des instantanés |
| P04 | `alerts.enabled` | Booléen | Oui | Entité | — | F08 |

## Données de référence
Aucune liste de valeurs stockée : formes et périodes sont des énumérations ; le catalogue d'indicateurs vient du registre.

## Contrôles « configuré »
| Code | Contrôle | Bloquant |
|------|----------|----------|
| C01 | Au moins un indicateur publié par un module installé | Non (« Installez un module qui publie des indicateurs. ») |
| C02 | Un tableau partagé par défaut pour l'entité | Non |

## Valeurs par défaut
`defaults.install(entity)` : tableau partagé « Direction » (code `direction`), idempotent, ne retire jamais un widget ajouté par le client.

## Contrat du registre (`omni/indicators.py`)
```python
register(Indicator(code="helpdesk.open_tickets", module="helpdesk", label=_("Open tickets"),
                   permission="helpdesk.report", unit="count", direction="down", domain="processes",
                   shapes=("kpi", "trend"), compute=fn))
# fn(*, entity_id, start, end, user) -> Value(value=…, series=[(label, value)…], rows=[{…}])
```
`user` vaut `None` pour les calculs système (instantanés) ; le registre vérifie le droit avant d'appeler `fn`.

**Portée des droits d'indicateur** : un indicateur est un agrégat de toute l'entité ; il n'est visible qu'avec le droit
de l'indicateur accordé sur **toute l'entité**. Un droit limité à une unité ne suffit pas (RG01), sinon il révélerait
les chiffres des autres unités.

**Tableau « Direction » livré** : ses widgets sont posés à la création seulement ; relancer `dashboards_defaults` ne
remet pas un widget que le client a retiré.

## Indicateurs publiés à ce jour
| Code | Module | Droit | Sorte | Sens |
|------|--------|-------|-------|------|
| helpdesk.open_tickets | 134 | helpdesk.report | stock | ↓ |
| helpdesk.breached_tickets | 134 | helpdesk.report | stock | ↓ |
| helpdesk.tickets_created | 134 | helpdesk.report | flux | ↓ |
| helpdesk.sla_compliance | 134 | helpdesk.report | flux (%) | ↑ |
| helpdesk.avg_resolution_hours | 134 | helpdesk.report | flux (h) | ↓ |
| helpdesk.satisfaction | 134 | helpdesk.report | flux (1–5) | ↑ |
| helpdesk.license_issues | 134 | helpdesk.manage_licenses | stock | ↓ |
| maintenance.open_work_orders | 35 | maintenance.report | stock | ↓ |
| maintenance.overdue_work_orders | 35 | maintenance.report | stock | ↓ |
| maintenance.preventive_ratio | 35 | maintenance.report | flux (%) | ↑ |
| maintenance.availability | 35 | maintenance.report | flux (%) | ↑ |
| maintenance.costs | 35 | maintenance.report | flux | ↓ |

Un **stock** est un niveau à l'instant (la période est ignorée ; tendance et courbe viennent des instantanés quotidiens).
Un **flux** se cumule sur la période (la tendance compare à la période précédente de même durée).
