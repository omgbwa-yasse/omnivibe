# États — module internal_audit_analytics

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Anomaly

```mermaid
stateDiagram-v2
  [*] --> open
  open --> justified : justify
  open --> escalated : escalate
  justified --> [*]
  escalated --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| justify | open | justified | `internal_audit_analytics.review_anomaly` | internal_audit_analytics.anomaly.justified | — | guard_justify | — |
| escalate | open | escalated | `internal_audit_analytics.review_anomaly` | internal_audit_analytics.anomaly.escalated | — | guard_escalate | — |

États finaux (objet verrouillé, archivable) : justified, escalated. Toute autre transition est interdite (409).
