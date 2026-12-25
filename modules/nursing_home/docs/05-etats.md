# États — module nursing_home

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Resident

```mermaid
stateDiagram-v2
  [*] --> active
  active --> hospitalised : hospitalise
  hospitalised --> active : come_back
  active --> left : leave
  hospitalised --> left : leave
  left --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| hospitalise | active | hospitalised | `nursing_home.change_resident` | — | oui | — | — |
| come_back | hospitalised | active | `nursing_home.change_resident` | — | — | — | — |
| leave | active, hospitalised | left | `nursing_home.change_resident` | nursing_home.resident.left | oui | — | effect_leave |

États finaux (objet verrouillé, archivable) : left. Toute autre transition est interdite (409).
