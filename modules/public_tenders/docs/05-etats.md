# États — module public_tenders

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Notice

```mermaid
stateDiagram-v2
  [*] --> new
  new --> followed : follow
  ignored --> followed : follow
  new --> ignored : ignore
  followed --> ignored : ignore
  new --> cancelled : cancel
  followed --> cancelled : cancel
  answered --> cancelled : cancel
  ignored --> cancelled : cancel
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| follow | new, ignored | followed | `public_tenders.change_notice` | — | — | — | — |
| ignore | new, followed | ignored | `public_tenders.change_notice` | — | oui | — | — |
| cancel | new, followed, answered, ignored | cancelled | `public_tenders.change_notice` | public_tenders.notice.cancelled | oui | — | — |

États finaux (objet verrouillé, archivable) : cancelled. Toute autre transition est interdite (409).

## Bid

```mermaid
stateDiagram-v2
  [*] --> study
  study --> decision : ask
  decision --> preparing : go
  study --> declined : no_go
  decision --> declined : no_go
  preparing --> ready : ready
  ready --> preparing : reopen
  ready --> submitted : submit
  submitted --> won : win
  submitted --> lost : lose
  study --> cancelled : cancel
  decision --> cancelled : cancel
  preparing --> cancelled : cancel
  ready --> cancelled : cancel
  submitted --> cancelled : cancel
  declined --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| ask | study | decision | `public_tenders.change_bid` | public_tenders.bid.decision_asked | — | guard_ask | — |
| go | decision | preparing | `public_tenders.decide_bid` | public_tenders.bid.go | — | guard_go | effect_go |
| no_go | study, decision | declined | `public_tenders.decide_bid` | public_tenders.bid.no_go | oui | guard_decide | effect_no_go |
| ready | preparing | ready | `public_tenders.change_bid` | — | — | guard_ready | — |
| reopen | ready | preparing | `public_tenders.change_bid` | — | — | — | — |
| submit | ready | submitted | `public_tenders.submit_bid` | public_tenders.bid.submitted | — | guard_submit | effect_submit |
| win | submitted | won | `public_tenders.submit_bid` | public_tenders.bid.won | — | guard_win | effect_win |
| lose | submitted | lost | `public_tenders.submit_bid` | public_tenders.bid.lost | — | guard_lose | effect_lose |
| cancel | study, decision, preparing, ready, submitted | cancelled | `public_tenders.decide_bid` | public_tenders.bid.cancelled | oui | — | effect_cancel |

États finaux (objet verrouillé, archivable) : declined, cancelled. Toute autre transition est interdite (409).

## Piece

```mermaid
stateDiagram-v2
  [*] --> todo
  todo --> ready : ready
  ready --> approved : approve
  ready --> todo : redo
  approved --> todo : redo
  skipped --> todo : redo
  todo --> skipped : skip
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| ready | todo | ready | `public_tenders.change_piece` | — | — | guard_piece_ready | — |
| approve | ready | approved | `public_tenders.check_piece` | — | — | guard_piece_approve | — |
| redo | ready, approved, skipped | todo | `public_tenders.change_piece` | — | — | guard_piece | — |
| skip | todo | skipped | `public_tenders.check_piece` | — | oui | guard_piece | — |

États finaux (objet verrouillé, archivable) : —. Toute autre transition est interdite (409).

## Appeal

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> sent : send
  sent --> accepted : accept
  sent --> rejected : reject
  accepted --> [*]
  rejected --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| send | draft | sent | `public_tenders.submit_bid` | public_tenders.appeal.sent | — | guard_appeal | effect_appeal_sent |
| accept | sent | accepted | `public_tenders.submit_bid` | — | oui | — | — |
| reject | sent | rejected | `public_tenders.submit_bid` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : accepted, rejected. Toute autre transition est interdite (409).

## Guarantee

```mermaid
stateDiagram-v2
  [*] --> requested
  requested --> issued : issue
  issued --> delivered : deliver
  issued --> released : release
  delivered --> released : release
  issued --> called : call
  delivered --> called : call
  requested --> cancelled : cancel
  released --> [*]
  called --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| issue | requested | issued | `public_tenders.change_guarantee` | — | — | guard_issue | — |
| deliver | issued | delivered | `public_tenders.change_guarantee` | — | — | — | — |
| release | issued, delivered | released | `public_tenders.change_guarantee` | public_tenders.guarantee.released | — | — | effect_release |
| call | issued, delivered | called | `public_tenders.change_guarantee` | public_tenders.guarantee.called | oui | — | — |
| cancel | requested | cancelled | `public_tenders.change_guarantee` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : released, called, cancelled. Toute autre transition est interdite (409).

## Contract

```mermaid
stateDiagram-v2
  [*] --> awarded
  awarded --> terminated : terminate
  running --> terminated : terminate
  suspended --> terminated : terminate
  closed --> [*]
  terminated --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| terminate | awarded, running, suspended | terminated | `public_tenders.decide_bid` | public_tenders.contract.terminated | oui | — | — |

États finaux (objet verrouillé, archivable) : closed, terminated. Toute autre transition est interdite (409).

## Statement

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> sent : send
  sent --> approved : approve
  approved --> paid : pay
  sent --> rejected : reject
  paid --> [*]
  rejected --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| send | draft | sent | `public_tenders.change_statement` | public_tenders.statement.sent | — | — | — |
| approve | sent | approved | `public_tenders.change_statement` | public_tenders.statement.approved | — | — | — |
| pay | approved | paid | `public_tenders.change_statement` | public_tenders.statement.paid | — | — | effect_paid |
| reject | sent | rejected | `public_tenders.change_statement` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : paid, rejected. Toute autre transition est interdite (409).
