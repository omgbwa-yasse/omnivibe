# États — module real_estate_agency

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Mandate

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> active : activate
  draft --> cancelled : cancel
  active --> cancelled : cancel
  completed --> [*]
  expired --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| activate | draft | active | `real_estate_agency.activate_mandate` | real_estate_agency.mandate.activated | — | guard_activate | — |
| cancel | draft, active | cancelled | `real_estate_agency.activate_mandate` | real_estate_agency.mandate.cancelled | oui | — | — |

États finaux (objet verrouillé, archivable) : completed, expired, cancelled. Toute autre transition est interdite (409).

## Lead

```mermaid
stateDiagram-v2
  [*] --> open
  open --> won : win
  open --> lost : lose
  won --> [*]
  lost --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| win | open | won | `real_estate_agency.change_lead` | — | — | — | — |
| lose | open | lost | `real_estate_agency.change_lead` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : won, lost. Toute autre transition est interdite (409).

## Visit

```mermaid
stateDiagram-v2
  [*] --> planned
  planned --> done : done
  planned --> no_show : no_show
  planned --> cancelled : cancel
  done --> [*]
  no_show --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| done | planned | done | `real_estate_agency.change_visit` | real_estate_agency.visit.done | — | — | — |
| no_show | planned | no_show | `real_estate_agency.change_visit` | — | — | — | — |
| cancel | planned | cancelled | `real_estate_agency.change_visit` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : done, no_show, cancelled. Toute autre transition est interdite (409).

## Offer

```mermaid
stateDiagram-v2
  [*] --> submitted
  submitted --> accepted : accept
  submitted --> refused : refuse
  submitted --> withdrawn : withdraw
  accepted --> [*]
  refused --> [*]
  withdrawn --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| accept | submitted | accepted | `real_estate_agency.decide_offer` | real_estate_agency.offer.accepted | — | — | accept_offer |
| refuse | submitted | refused | `real_estate_agency.decide_offer` | — | oui | — | — |
| withdraw | submitted | withdrawn | `real_estate_agency.change_offer` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : accepted, refused, withdrawn. Toute autre transition est interdite (409).

## Deal

```mermaid
stateDiagram-v2
  [*] --> signed
  signed --> closed : close
  signed --> cancelled : cancel
  closed --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| close | signed | closed | `real_estate_agency.close_deal` | real_estate_agency.deal.closed | — | — | effect_close_deal |
| cancel | signed | cancelled | `real_estate_agency.close_deal` | real_estate_agency.deal.cancelled | oui | — | effect_cancel_deal |

États finaux (objet verrouillé, archivable) : closed, cancelled. Toute autre transition est interdite (409).
