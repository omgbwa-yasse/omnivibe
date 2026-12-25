# États — module tontines

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Tontine

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> running : start
  running --> suspended : suspend
  suspended --> running : resume
  running --> closed : close
  closed --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| start | draft | running | `tontines.change_tontine` | tontines.tontine.started | — | guard_start | — |
| suspend | running | suspended | `tontines.close_session` | — | oui | — | — |
| resume | suspended | running | `tontines.close_session` | — | — | — | — |
| close | running | closed | `tontines.close_session` | tontines.tontine.closed | — | guard_close_tontine | effect_close_tontine |

États finaux (objet verrouillé, archivable) : closed. Toute autre transition est interdite (409).

## TontineMember

```mermaid
stateDiagram-v2
  [*] --> active
  active --> excluded : exclude
  active --> left : leave
  excluded --> [*]
  left --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| exclude | active | excluded | `tontines.close_session` | tontines.member.excluded | oui | guard_exclude | — |
| leave | active | left | `tontines.close_session` | — | oui | guard_exclude | — |

États finaux (objet verrouillé, archivable) : excluded, left. Toute autre transition est interdite (409).

## Session

```mermaid
stateDiagram-v2
  [*] --> planned
  planned --> open : open
  planned --> closed : close
  open --> closed : close
  closed --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| open | planned | open | `tontines.collect_session` | — | — | — | — |
| close | planned, open | closed | `tontines.close_session` | tontines.session.closed | — | guard_close | effect_close |

États finaux (objet verrouillé, archivable) : closed. Toute autre transition est interdite (409).

## Debt

```mermaid
stateDiagram-v2
  [*] --> open
  open --> guarantor : to_guarantor
  settled --> [*]
  written_off --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| to_guarantor | open | guarantor | `tontines.close_session` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : settled, written_off. Toute autre transition est interdite (409).

## Payout

```mermaid
stateDiagram-v2
  [*] --> due
  due --> paid : pay
  paid --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| pay | due | paid | `tontines.pay_pot` | tontines.pot.paid | — | guard_pay_payout | — |

États finaux (objet verrouillé, archivable) : paid. Toute autre transition est interdite (409).

## HandTransfer

```mermaid
stateDiagram-v2
  [*] --> requested
  requested --> approved : approve
  requested --> refused : refuse
  approved --> [*]
  refused --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| approve | requested | approved | `tontines.close_session` | tontines.hand.transferred | — | guard_approve_transfer | — |
| refuse | requested | refused | `tontines.close_session` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : approved, refused. Toute autre transition est interdite (409).

## RankSwap

```mermaid
stateDiagram-v2
  [*] --> requested
  requested --> approved : approve
  requested --> refused : refuse
  approved --> [*]
  refused --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| approve | requested | approved | `tontines.close_session` | — | — | guard_approve_swap | — |
| refuse | requested | refused | `tontines.close_session` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : approved, refused. Toute autre transition est interdite (409).

## Loan

```mermaid
stateDiagram-v2
  [*] --> requested
  requested --> approved : approve
  requested --> refused : refuse
  approved --> refused : refuse
  approved --> disbursed : disburse
  disbursed --> repaid : repay
  repaid --> [*]
  defaulted --> [*]
  refused --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| approve | requested | approved | `tontines.lend_tontine` | — | — | guard_approve_loan | — |
| refuse | requested, approved | refused | `tontines.lend_tontine` | — | oui | — | — |
| disburse | approved | disbursed | `tontines.lend_tontine` | tontines.loan.disbursed | — | guard_disburse | — |
| repay | disbursed | repaid | `tontines.lend_tontine` | — | — | — | — |

États finaux (objet verrouillé, archivable) : repaid, defaulted, refused. Toute autre transition est interdite (409).

## AidRequest

```mermaid
stateDiagram-v2
  [*] --> requested
  requested --> approved : approve
  requested --> refused : refuse
  approved --> refused : refuse
  approved --> paid : pay
  paid --> [*]
  refused --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| approve | requested | approved | `tontines.lend_tontine` | — | — | guard_approve_aid | — |
| refuse | requested, approved | refused | `tontines.lend_tontine` | — | oui | — | — |
| pay | approved | paid | `tontines.lend_tontine` | tontines.aid.paid | — | guard_pay_aid | — |

États finaux (objet verrouillé, archivable) : paid, refused. Toute autre transition est interdite (409).
