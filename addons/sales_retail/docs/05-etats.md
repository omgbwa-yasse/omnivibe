# États — module sales_retail

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Preorder

```mermaid
stateDiagram-v2
  [*] --> open
  open --> arrived : arrive
  open --> delivered : deliver
  arrived --> delivered : deliver
  open --> cancelled : cancel
  arrived --> cancelled : cancel
  delivered --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| arrive | open | arrived | `sales_retail.change_preorder` | sales_retail.preorder.arrived | — | — | — |
| deliver | open, arrived | delivered | `sales_retail.deliver_preorder` | sales_retail.preorder.delivered | — | — | effect_deliver |
| cancel | open, arrived | cancelled | `sales_retail.change_preorder` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : delivered, cancelled. Toute autre transition est interdite (409).

## SupplierReturn

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> sent : send
  sent --> credited : credit
  draft --> cancelled : cancel
  credited --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| send | draft | sent | `sales_retail.send_supplierreturn` | sales_retail.return.sent | — | guard_send | — |
| credit | sent | credited | `sales_retail.send_supplierreturn` | sales_retail.return.credited | — | guard_credit | — |
| cancel | draft | cancelled | `sales_retail.change_supplierreturn` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : credited, cancelled. Toute autre transition est interdite (409).
