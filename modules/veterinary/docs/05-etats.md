# États — module veterinary

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Visit

```mermaid
stateDiagram-v2
  [*] --> open
  open --> closed : close
  open --> cancelled : cancel
  closed --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| close | open | closed | `veterinary.treat_visit` | veterinary.visit.closed | — | guard_close | effect_close |
| cancel | open | cancelled | `veterinary.change_visit` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : closed, cancelled. Toute autre transition est interdite (409).
