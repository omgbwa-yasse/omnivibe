# États — module fishery

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Stocking

```mermaid
stateDiagram-v2
  [*] --> growing
  growing --> harvested : close
  harvested --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| close | growing | harvested | `fishery.change_stocking` | fishery.stocking.harvested | — | — | — |

États finaux (objet verrouillé, archivable) : harvested. Toute autre transition est interdite (409).

## Trip

```mermaid
stateDiagram-v2
  [*] --> at_sea
  at_sea --> landed : land
  landed --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| land | at_sea | landed | `fishery.change_trip` | fishery.trip.landed | — | guard_land | — |

États finaux (objet verrouillé, archivable) : landed. Toute autre transition est interdite (409).
