# États — module mining

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Blast

```mermaid
stateDiagram-v2
  [*] --> planned
  planned --> fired : fire
  fired --> reconciled : reconcile
  reconciled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| fire | planned | fired | `mining.fire_blast` | mining.blast.fired | — | guard_fire | — |
| reconcile | fired | reconciled | `mining.reconcile_blast` | mining.blast.reconciled | — | guard_reconcile | — |

États finaux (objet verrouillé, archivable) : reconciled. Toute autre transition est interdite (409).
