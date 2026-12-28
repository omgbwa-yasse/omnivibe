# États — module bookstore

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## SchoolList

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> published : publish
  published --> archived : archive
  published --> draft : revise
  archived --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| publish | draft | published | `bookstore.change_schoollist` | bookstore.list.published | — | — | — |
| archive | published | archived | `bookstore.change_schoollist` | — | — | — | — |
| revise | published | draft | `bookstore.change_schoollist` | — | — | — | — |

États finaux (objet verrouillé, archivable) : archived. Toute autre transition est interdite (409).
