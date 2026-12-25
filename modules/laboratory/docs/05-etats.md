# États — module laboratory

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## LabRequest

```mermaid
stateDiagram-v2
  [*] --> requested
  requested --> collected : collect
  collected --> analysed : analysed
  analysed --> validated : validate
  validated --> delivered : deliver
  validated --> analysed : reopen
  requested --> cancelled : cancel
  collected --> cancelled : cancel
  delivered --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| collect | requested | collected | `laboratory.collect_labrequest` | laboratory.request.collected | — | guard_collect | — |
| analysed | collected | analysed | `laboratory.analyse_labrequest` | — | — | guard_analysed | — |
| validate | analysed | validated | `laboratory.validate_labrequest` | laboratory.request.validated | — | guard_validate | — |
| deliver | validated | delivered | `laboratory.deliver_labrequest` | laboratory.request.delivered | — | — | effect_deliver |
| reopen | validated | analysed | `laboratory.validate_labrequest` | — | oui | — | — |
| cancel | requested, collected | cancelled | `laboratory.change_labrequest` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : delivered, cancelled. Toute autre transition est interdite (409).
