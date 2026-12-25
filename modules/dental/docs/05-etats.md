# États — module dental

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## TreatmentPlan

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> accepted : accept
  accepted --> done : finish
  draft --> cancelled : cancel
  accepted --> cancelled : cancel
  done --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| accept | draft | accepted | `dental.change_treatmentplan` | dental.plan.accepted | — | guard_accept | — |
| finish | accepted | done | `dental.treat_treatmentplan` | dental.plan.done | — | guard_finish | effect_finish |
| cancel | draft, accepted | cancelled | `dental.change_treatmentplan` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : done, cancelled. Toute autre transition est interdite (409).
