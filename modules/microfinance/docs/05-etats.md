# États — module microfinance

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Member

```mermaid
stateDiagram-v2
  [*] --> candidate
  candidate --> active : admit
  active --> suspended : suspend
  suspended --> active : reinstate
  active --> left : leave
  suspended --> left : leave
  left --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| admit | candidate | active | `microfinance.admit_member` | microfinance.member.admitted | — | guard_admit | — |
| suspend | active | suspended | `microfinance.admit_member` | — | oui | — | — |
| reinstate | suspended | active | `microfinance.admit_member` | — | — | — | — |
| leave | active, suspended | left | `microfinance.admit_member` | microfinance.member.left | oui | guard_leave | — |

États finaux (objet verrouillé, archivable) : left. Toute autre transition est interdite (409).

## SavingsAccount

```mermaid
stateDiagram-v2
  [*] --> active
  active --> blocked : block
  dormant --> blocked : block
  blocked --> active : unblock
  dormant --> active : reactivate
  active --> closed : close
  dormant --> closed : close
  closed --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| block | active, dormant | blocked | `microfinance.block_savingsaccount` | — | oui | — | — |
| unblock | blocked | active | `microfinance.block_savingsaccount` | — | — | — | — |
| reactivate | dormant | active | `microfinance.block_savingsaccount` | — | — | — | reactivate |
| close | active, dormant | closed | `microfinance.change_savingsaccount` | microfinance.savings.closed | oui | guard_close_account | — |

États finaux (objet verrouillé, archivable) : closed. Toute autre transition est interdite (409).

## StandingOrder

```mermaid
stateDiagram-v2
  [*] --> active
  active --> suspended : suspend
  suspended --> active : resume
  active --> ended : end
  suspended --> ended : end
  ended --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| suspend | active | suspended | `microfinance.change_standingorder` | — | oui | — | — |
| resume | suspended | active | `microfinance.change_standingorder` | — | — | — | — |
| end | active, suspended | ended | `microfinance.change_standingorder` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : ended. Toute autre transition est interdite (409).

## CashSession

```mermaid
stateDiagram-v2
  [*] --> open
  open --> closed : close
  closed --> validated : validate
  validated --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| close | open | closed | `microfinance.operate_cash` | microfinance.cash.closed | — | guard_close_session | — |
| validate | closed | validated | `microfinance.validate_cash` | microfinance.cash.validated | — | guard_validate_session | — |

États finaux (objet verrouillé, archivable) : validated. Toute autre transition est interdite (409).

## CashTransfer

```mermaid
stateDiagram-v2
  [*] --> sent
  sent --> received : receive
  sent --> cancelled : cancel
  received --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| receive | sent | received | `microfinance.operate_cash` | — | — | guard_receive_transfer | — |
| cancel | sent | cancelled | `microfinance.operate_cash` | — | oui | guard_cancel_transfer | — |

États finaux (objet verrouillé, archivable) : received, cancelled. Toute autre transition est interdite (409).

## Loan

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> submitted : submit
  submitted --> approved : approve
  submitted --> rejected : reject
  approved --> rejected : reject
  draft --> cancelled : cancel
  submitted --> cancelled : cancel
  approved --> cancelled : cancel
  approved --> disbursed : disburse
  disbursed --> closed : close
  disbursed --> written_off : write_off
  rejected --> [*]
  cancelled --> [*]
  closed --> [*]
  written_off --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| submit | draft | submitted | `microfinance.change_loan` | microfinance.loan.submitted | — | guard_submit | — |
| approve | submitted | approved | `microfinance.approve_loan` | microfinance.loan.approved | — | guard_approve | — |
| reject | submitted, approved | rejected | `microfinance.approve_loan` | microfinance.loan.rejected | oui | — | effect_refused |
| cancel | draft, submitted, approved | cancelled | `microfinance.change_loan` | — | oui | — | effect_refused |
| disburse | approved | disbursed | `microfinance.disburse_loan` | microfinance.loan.disbursed | — | guard_disburse | — |
| close | disbursed | closed | `microfinance.repay_loan` | microfinance.loan.closed | — | — | effect_release |
| write_off | disbursed | written_off | `microfinance.write_off_loan` | microfinance.loan.written_off | oui | guard_write_off | effect_write_off |

États finaux (objet verrouillé, archivable) : rejected, cancelled, closed, written_off. Toute autre transition est interdite (409).

## Guarantee

```mermaid
stateDiagram-v2
  [*] --> held
  held --> released : release
  held --> realized : realize
  released --> [*]
  realized --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| release | held | released | `microfinance.manage_guarantee` | microfinance.guarantee.released | — | guard_release | — |
| realize | held | realized | `microfinance.manage_guarantee` | microfinance.guarantee.realized | oui | guard_realize | — |

États finaux (objet verrouillé, archivable) : released, realized. Toute autre transition est interdite (409).

## CommitteeSession

```mermaid
stateDiagram-v2
  [*] --> open
  open --> closed : close
  closed --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| close | open | closed | `microfinance.approve_loan` | microfinance.committee.closed | — | guard_close_committee | — |

États finaux (objet verrouillé, archivable) : closed. Toute autre transition est interdite (409).

## ProvisionRun

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> validated : validate
  validated --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| validate | draft | validated | `microfinance.validate_provisions` | microfinance.provisions.validated | — | guard_validate_provisions | — |

États finaux (objet verrouillé, archivable) : validated. Toute autre transition est interdite (409).
