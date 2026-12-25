# États — module vehicle_rental

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Reservation

```mermaid
stateDiagram-v2
  [*] --> pending
  pending --> confirmed : confirm
  confirmed --> converted : convert
  pending --> cancelled : cancel
  confirmed --> cancelled : cancel
  confirmed --> no_show : no_show
  converted --> [*]
  cancelled --> [*]
  no_show --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| confirm | pending | confirmed | `vehicle_rental.manage_reservation` | vehicle_rental.reservation.confirmed | — | guard_confirm | — |
| convert | confirmed | converted | `vehicle_rental.manage_agreement` | — | — | — | convert |
| cancel | pending, confirmed | cancelled | `vehicle_rental.manage_reservation` | — | oui | — | — |
| no_show | confirmed | no_show | `vehicle_rental.manage_reservation` | — | — | — | — |

États finaux (objet verrouillé, archivable) : converted, cancelled, no_show. Toute autre transition est interdite (409).

## Agreement

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> open : open
  open --> returned : return
  draft --> cancelled : cancel
  returned --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| open | draft | open | `vehicle_rental.manage_agreement` | vehicle_rental.agreement.opened | — | guard_open | effect_open |
| return | open | returned | `vehicle_rental.manage_agreement` | vehicle_rental.agreement.returned | — | guard_return | — |
| cancel | draft | cancelled | `vehicle_rental.manage_agreement` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : returned, cancelled. Toute autre transition est interdite (409).

## FleetVehicle

```mermaid
stateDiagram-v2
  [*] --> available
  available --> maintenance : maintenance
  maintenance --> available : release
  available --> retired : retire
  maintenance --> retired : retire
  retired --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| maintenance | available | maintenance | `vehicle_rental.manage_fleetvehicle` | vehicle_rental.vehicle.maintenance | oui | — | effect_maintenance |
| release | maintenance | available | `vehicle_rental.manage_fleetvehicle` | — | — | — | effect_release |
| retire | available, maintenance | retired | `vehicle_rental.manage_fleetvehicle` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : retired. Toute autre transition est interdite (409).

## Transfer

```mermaid
stateDiagram-v2
  [*] --> planned
  planned --> on_road : depart
  on_road --> arrived : arrive
  planned --> cancelled : cancel
  on_road --> cancelled : cancel
  arrived --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| depart | planned | on_road | `vehicle_rental.manage_transfer` | — | — | guard_depart | — |
| arrive | on_road | arrived | `vehicle_rental.manage_transfer` | vehicle_rental.transfer.arrived | — | guard_arrive | — |
| cancel | planned, on_road | cancelled | `vehicle_rental.manage_transfer` | — | oui | — | effect_cancel_transfer |

États finaux (objet verrouillé, archivable) : arrived, cancelled. Toute autre transition est interdite (409).

## TrafficFine

```mermaid
stateDiagram-v2
  [*] --> received
  received --> recharged : recharge
  contested --> recharged : recharge
  received --> designated : designate
  contested --> designated : designate
  received --> company : company
  contested --> company : company
  received --> contested : contest
  recharged --> [*]
  designated --> [*]
  company --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| recharge | received, contested | recharged | `vehicle_rental.manage_trafficfine` | vehicle_rental.fine.recharged | — | guard_recharge | — |
| designate | received, contested | designated | `vehicle_rental.manage_trafficfine` | — | oui | guard_designate | — |
| company | received, contested | company | `vehicle_rental.manage_trafficfine` | — | oui | — | — |
| contest | received | contested | `vehicle_rental.manage_trafficfine` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : recharged, designated, company. Toute autre transition est interdite (409).

## Incident

```mermaid
stateDiagram-v2
  [*] --> declared
  declared --> insurer : to_insurer
  declared --> closed : close
  insurer --> closed : close
  closed --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| to_insurer | declared | insurer | `vehicle_rental.manage_incident` | vehicle_rental.incident.declared | — | guard_to_insurer | — |
| close | declared, insurer | closed | `vehicle_rental.manage_incident` | — | oui | — | effect_close_incident |

États finaux (objet verrouillé, archivable) : closed. Toute autre transition est interdite (409).
