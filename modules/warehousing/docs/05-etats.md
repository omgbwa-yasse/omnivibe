# États — module warehousing

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Receipt

```mermaid
stateDiagram-v2
  [*] --> expected
  expected --> arrived : arrive
  expected --> received : receive
  arrived --> received : receive
  expected --> cancelled : cancel
  received --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| arrive | expected | arrived | `warehousing.receive_receipt` | warehousing.receipt.arrived | — | guard_arrive | — |
| receive | expected, arrived | received | `warehousing.receive_receipt` | warehousing.receipt.received | — | guard_receive | — |
| cancel | expected | cancelled | `warehousing.receive_receipt` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : received, cancelled. Toute autre transition est interdite (409).

## Discrepancy

```mermaid
stateDiagram-v2
  [*] --> open
  open --> notified : notify
  open --> closed : close
  notified --> closed : close
  closed --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| notify | open | notified | `warehousing.receive_receipt` | warehousing.discrepancy.notified | — | guard_notify_discrepancy | — |
| close | open, notified | closed | `warehousing.receive_receipt` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : closed. Toute autre transition est interdite (409).

## PutawayTask

```mermaid
stateDiagram-v2
  [*] --> open
  open --> done : done
  done --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| done | open | done | `warehousing.move_stockunit` | — | — | guard_putaway | — |

États finaux (objet verrouillé, archivable) : done. Toute autre transition est interdite (409).

## CycleCount

```mermaid
stateDiagram-v2
  [*] --> planned
  planned --> counting : start
  counting --> validated : validate
  planned --> cancelled : cancel
  counting --> cancelled : cancel
  validated --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| start | planned | counting | `warehousing.count_stock` | — | — | guard_start_count | — |
| validate | counting | validated | `warehousing.validate_count` | warehousing.count.validated | — | guard_validate_count | — |
| cancel | planned, counting | cancelled | `warehousing.count_stock` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : validated, cancelled. Toute autre transition est interdite (409).

## Wave

```mermaid
stateDiagram-v2
  [*] --> open
  open --> released : release
  released --> closed : close
  closed --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| release | open | released | `warehousing.pick_order` | warehousing.wave.released | — | guard_release_wave | — |
| close | released | closed | `warehousing.pick_order` | — | — | guard_close_wave | — |

États finaux (objet verrouillé, archivable) : closed. Toute autre transition est interdite (409).

## Order

```mermaid
stateDiagram-v2
  [*] --> open
  open --> allocated : allocate
  open --> picked : pick
  allocated --> picked : pick
  picked --> shipped : ship
  open --> cancelled : cancel
  allocated --> cancelled : cancel
  shipped --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| allocate | open | allocated | `warehousing.pick_order` | — | — | guard_allocate | — |
| pick | open, allocated | picked | `warehousing.pick_order` | warehousing.order.picked | — | guard_pick | — |
| ship | picked | shipped | `warehousing.pick_order` | warehousing.order.shipped | — | guard_ship | effect_ship |
| cancel | open, allocated | cancelled | `warehousing.pick_order` | — | oui | guard_cancel_order | — |

États finaux (objet verrouillé, archivable) : shipped, cancelled. Toute autre transition est interdite (409).

## StorageAgreement

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> active : activate
  active --> ended : end
  ended --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| activate | draft | active | `warehousing.manage_storageagreement` | — | — | — | — |
| end | active | ended | `warehousing.manage_storageagreement` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : ended. Toute autre transition est interdite (409).
