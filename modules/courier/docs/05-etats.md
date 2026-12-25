# États — module courier

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## CourierOrder

```mermaid
stateDiagram-v2
  [*] --> created
  created --> assigned : assign
  assigned --> picked_up : pickup
  picked_up --> delivered : deliver
  assigned --> failed : fail
  picked_up --> failed : fail
  created --> cancelled : cancel
  assigned --> cancelled : cancel
  delivered --> [*]
  failed --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| assign | created | assigned | `courier.dispatch_order` | courier.order.assigned | — | guard_assign | — |
| pickup | assigned | picked_up | `courier.deliver_order` | courier.order.picked_up | — | guard_pickup | — |
| deliver | picked_up | delivered | `courier.deliver_order` | courier.order.delivered | — | guard_deliver | — |
| fail | assigned, picked_up | failed | `courier.deliver_order` | courier.order.failed | oui | guard_fail | — |
| cancel | created, assigned | cancelled | `courier.dispatch_order` | — | oui | guard_cancel | — |

États finaux (objet verrouillé, archivable) : delivered, failed, cancelled. Toute autre transition est interdite (409).

## Route

```mermaid
stateDiagram-v2
  [*] --> planned
  planned --> started : start
  started --> closed : close
  closed --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| start | planned | started | `courier.dispatch_order` | courier.route.started | — | guard_start_route | — |
| close | started | closed | `courier.dispatch_order` | — | — | guard_close_route | — |

États finaux (objet verrouillé, archivable) : closed. Toute autre transition est interdite (409).

## Incident

```mermaid
stateDiagram-v2
  [*] --> open
  open --> resolved : resolve
  resolved --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| resolve | open | resolved | `courier.deliver_order` | — | — | guard_resolve_incident | — |

États finaux (objet verrouillé, archivable) : resolved. Toute autre transition est interdite (409).

## Courier

```mermaid
stateDiagram-v2
  [*] --> off
  off --> available : start_shift
  available --> off : end_shift
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| start_shift | off | available | `courier.change_courier` | — | — | guard_start_shift | — |
| end_shift | available | off | `courier.change_courier` | — | — | guard_end_shift | — |

États finaux (objet verrouillé, archivable) : —. Toute autre transition est interdite (409).

## CashRemittance

```mermaid
stateDiagram-v2
  [*] --> open
  open --> validated : validate
  disputed --> validated : validate
  validated --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| validate | open, disputed | validated | `courier.settle_courier` | — | oui | guard_validate_remittance | — |

États finaux (objet verrouillé, archivable) : validated. Toute autre transition est interdite (409).

## CourierPayout

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> paid : pay
  paid --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| pay | draft | paid | `courier.settle_courier` | courier.courier.paid | — | guard_pay | — |

États finaux (objet verrouillé, archivable) : paid. Toute autre transition est interdite (409).

## MerchantPayout

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> paid : pay
  paid --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| pay | draft | paid | `courier.settle_courier` | courier.merchant.paid | — | guard_pay | — |

États finaux (objet verrouillé, archivable) : paid. Toute autre transition est interdite (409).
