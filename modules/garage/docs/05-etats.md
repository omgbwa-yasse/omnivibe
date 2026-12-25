# États — module garage

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## RepairOrder

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> quoted : quote
  quoted --> approved : approve
  draft --> in_progress : start
  quoted --> in_progress : start
  approved --> in_progress : start
  in_progress --> waiting_parts : wait_parts
  waiting_parts --> in_progress : resume
  in_progress --> done : finish
  done --> delivered : deliver
  draft --> cancelled : cancel
  quoted --> cancelled : cancel
  approved --> cancelled : cancel
  delivered --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| quote | draft | quoted | `garage.change_repairorder` | garage.order.quoted | — | guard_quote | — |
| approve | quoted | approved | `garage.change_repairorder` | garage.order.approved | — | guard_approve | — |
| start | draft, quoted, approved | in_progress | `garage.work_repairorder` | garage.order.started | — | guard_start | — |
| wait_parts | in_progress | waiting_parts | `garage.work_repairorder` | — | — | guard_wait | — |
| resume | waiting_parts | in_progress | `garage.work_repairorder` | — | — | guard_resume | — |
| finish | in_progress | done | `garage.work_repairorder` | garage.order.done | — | guard_finish | effect_done |
| deliver | done | delivered | `garage.deliver_repairorder` | garage.order.delivered | — | guard_deliver | effect_deliver |
| cancel | draft, quoted, approved | cancelled | `garage.change_repairorder` | garage.order.cancelled | oui | — | — |

États finaux (objet verrouillé, archivable) : delivered, cancelled. Toute autre transition est interdite (409).

## Booking

```mermaid
stateDiagram-v2
  [*] --> booked
  booked --> arrived : arrive
  booked --> no_show : no_show
  booked --> cancelled : cancel
  arrived --> [*]
  no_show --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| arrive | booked | arrived | `garage.change_booking` | — | — | — | effect_arrive |
| no_show | booked | no_show | `garage.change_booking` | — | — | — | — |
| cancel | booked | cancelled | `garage.change_booking` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : arrived, no_show, cancelled. Toute autre transition est interdite (409).

## WarrantyClaim

```mermaid
stateDiagram-v2
  [*] --> open
  open --> accepted : accept
  open --> refused : refuse
  accepted --> [*]
  refused --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| accept | open | accepted | `garage.decide_warrantyclaim` | garage.warranty.accepted | — | — | effect_accept_claim |
| refuse | open | refused | `garage.decide_warrantyclaim` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : accepted, refused. Toute autre transition est interdite (409).
