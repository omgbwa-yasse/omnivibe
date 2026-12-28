# États — module church_sunday_school

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Session

```mermaid
stateDiagram-v2
  [*] --> open
  open --> closed : close
  closed --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| close | open | closed | `church_sunday_school.change_session` | — | — | guard_close | — |

États finaux (objet verrouillé, archivable) : closed. Toute autre transition est interdite (409).
