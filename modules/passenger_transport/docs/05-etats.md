# États — module passenger_transport

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Ticket

```mermaid
stateDiagram-v2
  [*] --> paid
  paid --> boarded : board
  paid --> cancelled : cancel
  boarded --> [*]
  cancelled --> [*]
  no_show --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| board | paid | boarded | `passenger_transport.operate_trip` | — | — | guard_board | — |
| cancel | paid | cancelled | `passenger_transport.sell_ticket` | passenger_transport.ticket.cancelled | oui | guard_cancel_ticket | — |

États finaux (objet verrouillé, archivable) : boarded, cancelled, no_show. Toute autre transition est interdite (409).

## CashRemittance

```mermaid
stateDiagram-v2
  [*] --> open
  open --> validated : validate
  disputed --> validated : validate
  open --> disputed : dispute
  validated --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| validate | open, disputed | validated | `passenger_transport.check_cash` | passenger_transport.cash.validated | — | guard_validate_remittance | — |
| dispute | open | disputed | `passenger_transport.check_cash` | — | oui | guard_dispute | — |

États finaux (objet verrouillé, archivable) : validated. Toute autre transition est interdite (409).

## Complaint

```mermaid
stateDiagram-v2
  [*] --> open
  open --> answered : answer
  open --> closed : close
  answered --> closed : close
  closed --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| answer | open | answered | `passenger_transport.handle_complaint` | — | — | guard_answer | — |
| close | open, answered | closed | `passenger_transport.handle_complaint` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : closed. Toute autre transition est interdite (409).

## Trip

```mermaid
stateDiagram-v2
  [*] --> scheduled
  scheduled --> boarding : board
  boarding --> departed : depart
  departed --> arrived : arrive
  scheduled --> cancelled : cancel
  boarding --> cancelled : cancel
  arrived --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| board | scheduled | boarding | `passenger_transport.operate_trip` | — | — | — | — |
| depart | boarding | departed | `passenger_transport.operate_trip` | passenger_transport.trip.departed | — | guard_depart | effect_depart |
| arrive | departed | arrived | `passenger_transport.operate_trip` | passenger_transport.trip.arrived | — | — | effect_arrive |
| cancel | scheduled, boarding | cancelled | `passenger_transport.cancel_trip` | passenger_transport.trip.cancelled | oui | — | effect_cancel_trip |

États finaux (objet verrouillé, archivable) : arrived, cancelled. Toute autre transition est interdite (409).

## Parcel

```mermaid
stateDiagram-v2
  [*] --> registered
  arrived --> delivered : deliver
  registered --> returned : return
  arrived --> returned : return
  delivered --> [*]
  returned --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| deliver | arrived | delivered | `passenger_transport.change_parcel` | passenger_transport.parcel.delivered | — | guard_deliver_parcel | effect_deliver_parcel |
| return | registered, arrived | returned | `passenger_transport.change_parcel` | — | oui | — | effect_return_parcel |

États finaux (objet verrouillé, archivable) : delivered, returned. Toute autre transition est interdite (409).

## Bus

```mermaid
stateDiagram-v2
  [*] --> in_service
  in_service --> maintenance : maintenance
  maintenance --> in_service : back_in_service
  in_service --> retired : retire
  maintenance --> retired : retire
  retired --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| maintenance | in_service | maintenance | `passenger_transport.manage_bus` | — | oui | guard_maintenance | effect_maintenance |
| back_in_service | maintenance | in_service | `passenger_transport.manage_bus` | — | — | — | effect_back_in_service |
| retire | in_service, maintenance | retired | `passenger_transport.manage_bus` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : retired. Toute autre transition est interdite (409).
