# États — module associations

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Association

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> active : activate
  suspended --> active : activate
  active --> suspended : suspend
  draft --> dissolved : dissolve
  active --> dissolved : dissolve
  suspended --> dissolved : dissolve
  dissolved --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| activate | draft, suspended | active | `associations.manage_association` | associations.association.activated | — | guard_activate | — |
| suspend | active | suspended | `associations.manage_association` | — | oui | — | — |
| dissolve | draft, active, suspended | dissolved | `associations.manage_association` | associations.association.dissolved | oui | — | — |

États finaux (objet verrouillé, archivable) : dissolved. Toute autre transition est interdite (409).

## Statute

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> in_force : adopt
  superseded --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| adopt | draft | in_force | `associations.manage_association` | associations.statute.adopted | — | guard_adopt_statute | — |

États finaux (objet verrouillé, archivable) : superseded. Toute autre transition est interdite (409).

## Meeting

```mermaid
stateDiagram-v2
  [*] --> planned
  planned --> convened : convene
  convened --> held : open
  held --> closed : close
  planned --> cancelled : cancel
  convened --> cancelled : cancel
  closed --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| convene | planned | convened | `associations.manage_meeting` | associations.meeting.convened | — | guard_convene | — |
| open | convened | held | `associations.manage_meeting` | — | — | guard_open | — |
| close | held | closed | `associations.manage_meeting` | associations.meeting.closed | — | guard_close | — |
| cancel | planned, convened | cancelled | `associations.manage_meeting` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : closed, cancelled. Toute autre transition est interdite (409).

## Election

```mermaid
stateDiagram-v2
  [*] --> open
  open --> voting : start_vote
  voting --> proclaimed : proclaim
  open --> cancelled : cancel
  voting --> cancelled : cancel
  proclaimed --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| start_vote | open | voting | `associations.manage_meeting` | — | — | — | — |
| proclaim | voting | proclaimed | `associations.manage_meeting` | associations.election.proclaimed | — | guard_proclaim | — |
| cancel | open, voting | cancelled | `associations.manage_meeting` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : proclaimed, cancelled. Toute autre transition est interdite (409).

## LegalFiling

```mermaid
stateDiagram-v2
  [*] --> todo
  todo --> filed : file
  filed --> accepted : accept
  accepted --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| file | todo | filed | `associations.manage_association` | — | — | — | — |
| accept | filed | accepted | `associations.manage_association` | — | — | — | — |

États finaux (objet verrouillé, archivable) : accepted. Toute autre transition est interdite (409).

## Member

```mermaid
stateDiagram-v2
  [*] --> applicant
  applicant --> active : admit
  applicant --> rejected : reject
  active --> suspended : suspend
  suspended --> active : reinstate
  active --> resigned : resign
  suspended --> resigned : resign
  active --> excluded : exclude
  suspended --> excluded : exclude
  active --> deceased : decease
  suspended --> deceased : decease
  rejected --> [*]
  resigned --> [*]
  excluded --> [*]
  deceased --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| admit | applicant | active | `associations.admit_member` | associations.member.admitted | — | guard_admit | — |
| reject | applicant | rejected | `associations.admit_member` | — | oui | — | — |
| suspend | active | suspended | `associations.admit_member` | associations.member.suspended | oui | — | — |
| reinstate | suspended | active | `associations.admit_member` | — | — | — | — |
| resign | active, suspended | resigned | `associations.change_member` | associations.member.left | oui | — | — |
| exclude | active, suspended | excluded | `associations.admit_member` | associations.member.left | oui | — | — |
| decease | active, suspended | deceased | `associations.admit_member` | associations.member.deceased | — | — | — |

États finaux (objet verrouillé, archivable) : rejected, resigned, excluded, deceased. Toute autre transition est interdite (409).

## DuesCall

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> issued : issue
  issued --> closed : close
  closed --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| issue | draft | issued | `associations.manage_dues` | associations.dues.issued | — | guard_issue_call | — |
| close | issued | closed | `associations.manage_dues` | — | — | — | — |

États finaux (objet verrouillé, archivable) : closed. Toute autre transition est interdite (409).

## Payment

```mermaid
stateDiagram-v2
  [*] --> recorded
  recorded --> cancelled : cancel
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| cancel | recorded | cancelled | `associations.cancel_payment` | associations.payment.cancelled | oui | — | — |

États finaux (objet verrouillé, archivable) : cancelled. Toute autre transition est interdite (409).

## Remittance

```mermaid
stateDiagram-v2
  [*] --> due
  due --> paid : pay
  paid --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| pay | due | paid | `associations.manage_dues` | associations.remittance.paid | — | — | effect_pay_remittance |

États finaux (objet verrouillé, archivable) : paid. Toute autre transition est interdite (409).

## Activity

```mermaid
stateDiagram-v2
  [*] --> planned
  planned --> running : start
  running --> done : finish
  planned --> cancelled : cancel
  running --> cancelled : cancel
  done --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| start | planned | running | `associations.change_activity` | — | — | — | — |
| finish | running | done | `associations.change_activity` | — | — | — | — |
| cancel | planned, running | cancelled | `associations.change_activity` | — | — | — | — |

États finaux (objet verrouillé, archivable) : done, cancelled. Toute autre transition est interdite (409).

## SolidarityRequest

```mermaid
stateDiagram-v2
  [*] --> submitted
  submitted --> approved : approve
  submitted --> rejected : reject
  approved --> paid : pay
  rejected --> [*]
  paid --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| approve | submitted | approved | `associations.decide_aid` | associations.aid.approved | — | guard_approve_aid | — |
| reject | submitted | rejected | `associations.decide_aid` | — | oui | — | — |
| pay | approved | paid | `associations.pay_aid` | associations.aid.paid | — | — | effect_pay_aid |

États finaux (objet verrouillé, archivable) : rejected, paid. Toute autre transition est interdite (409).

## Investiture

```mermaid
stateDiagram-v2
  [*] --> proposed
  proposed --> invested : invest
  proposed --> rejected : reject
  proposed --> withdrawn : withdraw
  invested --> withdrawn : withdraw
  rejected --> [*]
  withdrawn --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| invest | proposed | invested | `associations.invest_candidate` | associations.candidate.invested | — | — | — |
| reject | proposed | rejected | `associations.invest_candidate` | — | oui | — | — |
| withdraw | proposed, invested | withdrawn | `associations.invest_candidate` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : rejected, withdrawn. Toute autre transition est interdite (409).
