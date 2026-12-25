# États — module optician

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## OpticalOrder

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> ordered : order
  ordered --> received : receive
  received --> delivered : deliver
  draft --> cancelled : cancel
  ordered --> cancelled : cancel
  delivered --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| order | draft | ordered | `optician.change_opticalorder` | optician.order.ordered | — | guard_order | — |
| receive | ordered | received | `optician.change_opticalorder` | optician.order.received | — | — | — |
| deliver | received | delivered | `optician.deliver_opticalorder` | optician.order.delivered | — | — | effect_deliver |
| cancel | draft, ordered | cancelled | `optician.change_opticalorder` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : delivered, cancelled. Toute autre transition est interdite (409).
