# États — module insurance_brokerage

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Policy

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> issued : issue
  issued --> active : activate
  suspended --> active : activate
  active --> suspended : suspend
  active --> expired : expire
  suspended --> expired : expire
  active --> renewed : mark_renewed
  expired --> renewed : mark_renewed
  draft --> cancelled : cancel
  issued --> cancelled : cancel
  active --> cancelled : cancel
  suspended --> cancelled : cancel
  expired --> [*]
  renewed --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| issue | draft | issued | `insurance_brokerage.issue_policy` | insurance_brokerage.policy.issued | — | guard_issue | effect_issue |
| activate | issued, suspended | active | `insurance_brokerage.issue_policy` | insurance_brokerage.policy.activated | — | guard_activate | — |
| suspend | active | suspended | `insurance_brokerage.change_policy` | insurance_brokerage.policy.suspended | oui | — | — |
| expire | active, suspended | expired | `insurance_brokerage.change_policy` | insurance_brokerage.policy.expired | — | — | — |
| mark_renewed | active, expired | renewed | `insurance_brokerage.add_policy` | — | — | — | — |
| cancel | draft, issued, active, suspended | cancelled | `insurance_brokerage.cancel_policy` | insurance_brokerage.policy.cancelled | oui | — | effect_cancel |

États finaux (objet verrouillé, archivable) : expired, renewed, cancelled. Toute autre transition est interdite (409).

## Certificate

```mermaid
stateDiagram-v2
  [*] --> valid
  valid --> cancelled : cancel
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| cancel | valid | cancelled | `insurance_brokerage.issue_policy` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : cancelled. Toute autre transition est interdite (409).

## Remittance

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> sent : send
  sent --> settled : settle
  settled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| send | draft | sent | `insurance_brokerage.send_remittance` | insurance_brokerage.remittance.sent | — | — | effect_send |
| settle | sent | settled | `insurance_brokerage.send_remittance` | — | — | — | — |

États finaux (objet verrouillé, archivable) : settled. Toute autre transition est interdite (409).

## Quote

```mermaid
stateDiagram-v2
  [*] --> open
  open --> accepted : accept
  open --> lost : lose
  accepted --> [*]
  lost --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| accept | open | accepted | `insurance_brokerage.change_quote` | — | — | — | — |
| lose | open | lost | `insurance_brokerage.change_quote` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : accepted, lost. Toute autre transition est interdite (409).

## Mandate

```mermaid
stateDiagram-v2
  [*] --> active
  active --> revoked : revoke
  revoked --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| revoke | active | revoked | `insurance_brokerage.change_policy` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : revoked. Toute autre transition est interdite (409).

## Complaint

```mermaid
stateDiagram-v2
  [*] --> received
  received --> acknowledged : acknowledge
  received --> answered : answer
  acknowledged --> answered : answer
  answered --> closed : close
  closed --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| acknowledge | received | acknowledged | `insurance_brokerage.handle_complaint` | — | — | guard_acknowledge | — |
| answer | received, acknowledged | answered | `insurance_brokerage.handle_complaint` | insurance_brokerage.complaint.answered | — | guard_answer | — |
| close | answered | closed | `insurance_brokerage.handle_complaint` | — | — | — | — |

États finaux (objet verrouillé, archivable) : closed. Toute autre transition est interdite (409).

## Claim

```mermaid
stateDiagram-v2
  [*] --> declared
  declared --> sent : send
  sent --> expertise : assess
  sent --> settled : settle
  expertise --> settled : settle
  sent --> rejected : reject
  expertise --> rejected : reject
  settled --> closed : close
  rejected --> closed : close
  closed --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| send | declared | sent | `insurance_brokerage.change_claim` | insurance_brokerage.claim.sent | — | guard_send_claim | — |
| assess | sent | expertise | `insurance_brokerage.change_claim` | — | — | — | — |
| settle | sent, expertise | settled | `insurance_brokerage.change_claim` | insurance_brokerage.claim.settled | — | guard_settle | — |
| reject | sent, expertise | rejected | `insurance_brokerage.change_claim` | — | oui | — | — |
| close | settled, rejected | closed | `insurance_brokerage.change_claim` | — | — | guard_close_claim | — |

États finaux (objet verrouillé, archivable) : closed. Toute autre transition est interdite (409).
