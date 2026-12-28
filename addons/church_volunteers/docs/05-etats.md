# États — module church_volunteers

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Assignment

```mermaid
stateDiagram-v2
  [*] --> planned
  planned --> confirmed : confirm
  planned --> declined : decline
  confirmed --> declined : decline
  planned --> done : served
  confirmed --> done : served
  planned --> absent : absent
  confirmed --> absent : absent
  declined --> [*]
  done --> [*]
  absent --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| confirm | planned | confirmed | `church_volunteers.change_assignment` | — | — | — | — |
| decline | planned, confirmed | declined | `church_volunteers.change_assignment` | — | oui | — | — |
| served | planned, confirmed | done | `church_volunteers.change_assignment` | — | — | — | — |
| absent | planned, confirmed | absent | `church_volunteers.change_assignment` | — | — | — | — |

États finaux (objet verrouillé, archivable) : declined, done, absent. Toute autre transition est interdite (409).

## Swap

```mermaid
stateDiagram-v2
  [*] --> asked
  asked --> accepted : accept
  asked --> refused : refuse
  accepted --> [*]
  refused --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| accept | asked | accepted | `church_volunteers.change_swap` | — | — | — | effect_accept_swap |
| refuse | asked | refused | `church_volunteers.change_swap` | — | — | — | — |

États finaux (objet verrouillé, archivable) : accepted, refused. Toute autre transition est interdite (409).
