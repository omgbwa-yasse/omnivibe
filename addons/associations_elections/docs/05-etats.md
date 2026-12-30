# États — module associations_elections

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## OnlineBallot

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> open : open
  open --> closed : close
  draft --> cancelled : cancel
  open --> cancelled : cancel
  closed --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| open | draft | open | `associations_elections.change_onlineballot` | — | — | guard_open | effect_open |
| close | open | closed | `associations_elections.change_onlineballot` | — | — | guard_close | effect_close |
| cancel | draft, open | cancelled | `associations_elections.change_onlineballot` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : closed, cancelled. Toute autre transition est interdite (409).
