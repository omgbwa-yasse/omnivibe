# États — module farming

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## CropCycle

```mermaid
stateDiagram-v2
  [*] --> planned
  planned --> growing : sow
  growing --> harvested : close_harvest
  planned --> failed : fail
  growing --> failed : fail
  harvested --> [*]
  failed --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| sow | planned | growing | `farming.change_cropcycle` | farming.cycle.sown | — | guard_sow | — |
| close_harvest | growing | harvested | `farming.harvest_cropcycle` | farming.cycle.harvested | — | — | — |
| fail | planned, growing | failed | `farming.change_cropcycle` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : harvested, failed. Toute autre transition est interdite (409).
