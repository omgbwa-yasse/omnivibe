# États — module manufacturing

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Bom

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> active : activate
  active --> obsolete : obsolete
  active --> draft : revise
  obsolete --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| activate | draft | active | `manufacturing.manage_bom` | manufacturing.bom.activated | — | guard_activate | — |
| obsolete | active | obsolete | `manufacturing.manage_bom` | manufacturing.bom.obsoleted | — | — | — |
| revise | active | draft | `manufacturing.manage_bom` | — | — | — | — |

États finaux (objet verrouillé, archivable) : obsolete. Toute autre transition est interdite (409).

## ManufacturingOrder

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> confirmed : confirm
  confirmed --> done : finish
  in_progress --> done : finish
  draft --> cancelled : cancel
  confirmed --> cancelled : cancel
  in_progress --> cancelled : cancel
  done --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| confirm | draft | confirmed | `manufacturing.plan_manufacturingorder` | manufacturing.order.confirmed | — | guard_confirm | — |
| finish | confirmed, in_progress | done | `manufacturing.produce_manufacturingorder` | manufacturing.order.done | — | guard_finish | — |
| cancel | draft, confirmed, in_progress | cancelled | `manufacturing.plan_manufacturingorder` | manufacturing.order.cancelled | oui | guard_cancel | — |

États finaux (objet verrouillé, archivable) : done, cancelled. Toute autre transition est interdite (409).
