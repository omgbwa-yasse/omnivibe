# États — module paramedical

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Session

```mermaid
stateDiagram-v2
  [*] --> planned
  planned --> done : done
  planned --> no_show : no_show
  planned --> cancelled : cancel
  done --> [*]
  no_show --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| done | planned | done | `paramedical.treat_session` | paramedical.session.done | — | — | effect_done |
| no_show | planned | no_show | `paramedical.treat_session` | paramedical.session.no_show | — | — | effect_no_show |
| cancel | planned | cancelled | `paramedical.change_session` | — | oui | guard_cancel | — |

États finaux (objet verrouillé, archivable) : done, no_show, cancelled. Toute autre transition est interdite (409).
