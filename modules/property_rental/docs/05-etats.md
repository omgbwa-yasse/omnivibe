# États — module property_rental

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Lease

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> active : activate
  active --> notice : give_notice
  active --> ended : end
  notice --> ended : end
  draft --> cancelled : cancel
  ended --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| activate | draft | active | `property_rental.activate_lease` | property_rental.lease.activated | — | guard_activate | effect_activate |
| give_notice | active | notice | `property_rental.end_lease` | property_rental.lease.notice_given | oui | — | effect_notice |
| end | active, notice | ended | `property_rental.end_lease` | property_rental.lease.ended | — | guard_end | effect_end |
| cancel | draft | cancelled | `property_rental.activate_lease` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : ended, cancelled. Toute autre transition est interdite (409).

## OwnerStatement

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> validated : validate
  validated --> paid : pay
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| validate | draft | validated | `property_rental.validate_ownerstatement` | property_rental.statement.validated | — | guard_validate_statement | — |
| pay | validated | paid | `property_rental.pay_ownerstatement` | property_rental.statement.paid | — | guard_pay_statement | — |

États finaux (objet verrouillé, archivable) : —. Toute autre transition est interdite (409).

## Incident

```mermaid
stateDiagram-v2
  [*] --> open
  open --> in_progress : start
  open --> done : close
  in_progress --> done : close
  open --> cancelled : cancel
  in_progress --> cancelled : cancel
  done --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| start | open | in_progress | `property_rental.change_incident` | — | — | — | — |
| close | open, in_progress | done | `property_rental.change_incident` | property_rental.incident.closed | — | — | effect_close_incident |
| cancel | open, in_progress | cancelled | `property_rental.change_incident` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : done, cancelled. Toute autre transition est interdite (409).
