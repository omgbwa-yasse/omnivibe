# États — module livestock

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Animal

```mermaid
stateDiagram-v2
  [*] --> alive
  alive --> dead : die
  sold --> [*]
  slaughtered --> [*]
  dead --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| die | alive | dead | `livestock.change_animal` | livestock.animal.dead | oui | — | — |

États finaux (objet verrouillé, archivable) : sold, slaughtered, dead. Toute autre transition est interdite (409).

## Breeding

```mermaid
stateDiagram-v2
  [*] --> served
  served --> pregnant : confirm
  served --> empty : empty
  pregnant --> lost : lose
  empty --> [*]
  born --> [*]
  lost --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| confirm | served | pregnant | `livestock.change_breeding` | — | — | — | — |
| empty | served | empty | `livestock.change_breeding` | — | — | — | — |
| lose | pregnant | lost | `livestock.change_breeding` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : empty, born, lost. Toute autre transition est interdite (409).
