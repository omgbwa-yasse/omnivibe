# États — module budgets_control

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## VarianceAlert

```mermaid
stateDiagram-v2
  [*] --> open
  open --> explained : explain
  explained --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| explain | open | explained | `budgets_control.explain_variancealert` | budgets_control.alert.explained | — | guard_explain | — |

États finaux (objet verrouillé, archivable) : explained. Toute autre transition est interdite (409).
