# États — module crm

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Lead

```mermaid
stateDiagram-v2
  [*] --> new
  new --> contacted : mark_contacted
  new --> qualified : qualify
  contacted --> qualified : qualify
  new --> converted : convert
  contacted --> converted : convert
  qualified --> converted : convert
  new --> disqualified : disqualify
  contacted --> disqualified : disqualify
  qualified --> disqualified : disqualify
  disqualified --> new : reopen
  converted --> [*]
  disqualified --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| mark_contacted | new | contacted | `crm.change_lead` | — | — | — | — |
| qualify | new, contacted | qualified | `crm.change_lead` | crm.lead.qualified | — | — | — |
| convert | new, contacted, qualified | converted | `crm.convert_lead` | crm.lead.converted | — | guard_convert | effect_convert |
| disqualify | new, contacted, qualified | disqualified | `crm.change_lead` | crm.lead.disqualified | oui | — | — |
| reopen | disqualified | new | `crm.change_lead` | — | — | — | — |

États finaux (objet verrouillé, archivable) : converted, disqualified. Toute autre transition est interdite (409).

## Opportunity

```mermaid
stateDiagram-v2
  [*] --> open
  open --> won : win
  open --> lost : lose
  won --> open : reopen
  lost --> open : reopen
  won --> [*]
  lost --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| win | open | won | `crm.close_opportunity` | crm.opportunity.won | — | — | effect_win |
| lose | open | lost | `crm.close_opportunity` | crm.opportunity.lost | oui | guard_lose | effect_lose |
| reopen | won, lost | open | `crm.reopen_opportunity` | crm.opportunity.reopened | — | — | effect_reopen |

États finaux (objet verrouillé, archivable) : won, lost. Toute autre transition est interdite (409).

## Activity

```mermaid
stateDiagram-v2
  [*] --> planned
  planned --> done : done
  planned --> cancelled : cancel
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| done | planned | done | `crm.change_activity` | crm.activity.done | — | — | effect_done |
| cancel | planned | cancelled | `crm.change_activity` | — | oui | — | effect_cancel_activity |

États finaux (objet verrouillé, archivable) : —. Toute autre transition est interdite (409).

## Enrollment

```mermaid
stateDiagram-v2
  [*] --> active
  active --> stopped : stop
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| stop | active | stopped | `crm.change_enrollment` | — | oui | — | effect_stop |

États finaux (objet verrouillé, archivable) : —. Toute autre transition est interdite (409).
