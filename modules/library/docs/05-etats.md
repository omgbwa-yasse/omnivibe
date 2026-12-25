# États — module library

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Item

```mermaid
stateDiagram-v2
  [*] --> available
  available --> repair : repair
  repair --> available : back_on_shelf
  lost --> available : back_on_shelf
  available --> withdrawn : withdraw
  repair --> withdrawn : withdraw
  lost --> withdrawn : withdraw
  withdrawn --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| repair | available | repair | `library.change_item` | — | oui | — | — |
| back_on_shelf | repair, lost | available | `library.change_item` | — | — | — | — |
| withdraw | available, repair, lost | withdrawn | `library.weed_item` | library.item.withdrawn | oui | — | — |

États finaux (objet verrouillé, archivable) : withdrawn. Toute autre transition est interdite (409).

## Hold

```mermaid
stateDiagram-v2
  [*] --> waiting
  waiting --> cancelled : cancel
  ready --> cancelled : cancel
  fulfilled --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| cancel | waiting, ready | cancelled | `library.change_hold` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : fulfilled, cancelled. Toute autre transition est interdite (409).
