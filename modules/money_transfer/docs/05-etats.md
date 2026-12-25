# États — module money_transfer

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Transfer

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> on_hold : hold
  draft --> available : release
  on_hold --> available : release
  available --> paid : pay
  available --> cancelled : cancel
  on_hold --> cancelled : cancel
  on_hold --> rejected : reject
  paid --> [*]
  cancelled --> [*]
  expired --> [*]
  rejected --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| hold | draft | on_hold | `money_transfer.send_transfer` | money_transfer.transfer.held | oui | — | — |
| release | draft, on_hold | available | `money_transfer.send_transfer` | money_transfer.transfer.available | — | guard_release | — |
| pay | available | paid | `money_transfer.pay_transfer` | money_transfer.transfer.paid | — | — | — |
| cancel | available, on_hold | cancelled | `money_transfer.cancel_transfer` | money_transfer.transfer.cancelled | oui | — | effect_cancel |
| reject | on_hold | rejected | `money_transfer.review_transfer` | — | oui | — | effect_cancel |

États finaux (objet verrouillé, archivable) : paid, cancelled, expired, rejected. Toute autre transition est interdite (409).

## TransferAmendment

```mermaid
stateDiagram-v2
  [*] --> requested
  requested --> applied : apply
  requested --> refused : refuse
  applied --> [*]
  refused --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| apply | requested | applied | `money_transfer.review_transfer` | money_transfer.transfer.amended | — | guard_apply_amendment | — |
| refuse | requested | refused | `money_transfer.review_transfer` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : applied, refused. Toute autre transition est interdite (409).

## Exchange

```mermaid
stateDiagram-v2
  [*] --> done
  done --> cancelled : cancel
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| cancel | done | cancelled | `money_transfer.cancel_transfer` | — | oui | guard_cancel_exchange | — |

États finaux (objet verrouillé, archivable) : cancelled. Toute autre transition est interdite (409).

## FloatRequest

```mermaid
stateDiagram-v2
  [*] --> requested
  requested --> approved : approve
  requested --> refused : refuse
  approved --> refused : refuse
  approved --> done : execute
  done --> [*]
  refused --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| approve | requested | approved | `money_transfer.manage_network` | — | — | guard_approve_request | — |
| refuse | requested, approved | refused | `money_transfer.manage_network` | — | oui | — | — |
| execute | approved | done | `money_transfer.manage_network` | money_transfer.float.moved | — | guard_execute_request | — |

États finaux (objet verrouillé, archivable) : done, refused. Toute autre transition est interdite (409).

## TillCount

```mermaid
stateDiagram-v2
  [*] --> counted
  counted --> validated : validate
  validated --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| validate | counted | validated | `money_transfer.manage_network` | — | — | guard_validate_count | — |

États finaux (objet verrouillé, archivable) : validated. Toute autre transition est interdite (409).

## CommissionStatement

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> approved : approve
  approved --> paid : pay
  paid --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| approve | draft | approved | `money_transfer.manage_commissions` | — | — | guard_approve_statement | — |
| pay | approved | paid | `money_transfer.manage_commissions` | money_transfer.commission.paid | — | — | — |

États finaux (objet verrouillé, archivable) : paid. Toute autre transition est interdite (409).

## Settlement

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> confirmed : confirm
  confirmed --> settled : settle
  settled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| confirm | draft | confirmed | `money_transfer.manage_commissions` | — | — | — | — |
| settle | confirmed | settled | `money_transfer.manage_commissions` | money_transfer.settlement.settled | — | guard_settle | — |

États finaux (objet verrouillé, archivable) : settled. Toute autre transition est interdite (409).

## Agent

```mermaid
stateDiagram-v2
  [*] --> active
  active --> suspended : suspend
  suspended --> active : reactivate
  active --> terminated : terminate
  suspended --> terminated : terminate
  terminated --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| suspend | active | suspended | `money_transfer.manage_network` | money_transfer.agent.suspended | oui | — | effect_suspend |
| reactivate | suspended | active | `money_transfer.manage_network` | — | — | — | effect_reactivate |
| terminate | active, suspended | terminated | `money_transfer.manage_network` | — | oui | guard_terminate | — |

États finaux (objet verrouillé, archivable) : terminated. Toute autre transition est interdite (409).
