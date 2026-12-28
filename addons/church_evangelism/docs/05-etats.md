# États — module church_evangelism

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Campaign

```mermaid
stateDiagram-v2
  [*] --> planned
  planned --> running : launch
  running --> closed : close
  closed --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| launch | planned | running | `church_evangelism.change_campaign` | — | — | — | — |
| close | running | closed | `church_evangelism.change_campaign` | church_evangelism.campaign.closed | — | — | — |

États finaux (objet verrouillé, archivable) : closed. Toute autre transition est interdite (409).

## Outing

```mermaid
stateDiagram-v2
  [*] --> planned
  planned --> done : done
  planned --> cancelled : cancel
  done --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| done | planned | done | `church_evangelism.change_outing` | — | — | — | — |
| cancel | planned | cancelled | `church_evangelism.change_outing` | — | — | — | — |

États finaux (objet verrouillé, archivable) : done, cancelled. Toute autre transition est interdite (409).

## FieldContact

```mermaid
stateDiagram-v2
  [*] --> new
  new --> followed : followed
  new --> lost : lost
  followed --> lost : lost
  visitor --> [*]
  lost --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| followed | new | followed | `church_evangelism.change_fieldcontact` | — | — | — | — |
| lost | new, followed | lost | `church_evangelism.change_fieldcontact` | — | — | — | — |

États finaux (objet verrouillé, archivable) : visitor, lost. Toute autre transition est interdite (409).
