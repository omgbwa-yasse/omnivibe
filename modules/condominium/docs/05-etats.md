# États — module condominium

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Budget

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> voted : vote
  voted --> closed : close
  closed --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| vote | draft | voted | `condominium.vote_budget` | condominium.budget.voted | — | guard_vote_budget | — |
| close | voted | closed | `condominium.vote_budget` | — | — | — | — |

États finaux (objet verrouillé, archivable) : closed. Toute autre transition est interdite (409).

## FundCall

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> issued : issue
  draft --> cancelled : cancel
  issued --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| issue | draft | issued | `condominium.issue_fundcall` | condominium.call.issued | — | guard_issue_call | effect_issue_call |
| cancel | draft | cancelled | `condominium.issue_fundcall` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : issued, cancelled. Toute autre transition est interdite (409).

## Assembly

```mermaid
stateDiagram-v2
  [*] --> planned
  planned --> convened : convene
  convened --> held : hold
  held --> closed : close
  planned --> cancelled : cancel
  convened --> cancelled : cancel
  closed --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| convene | planned | convened | `condominium.manage_assembly` | condominium.assembly.convened | — | guard_convene | — |
| hold | convened | held | `condominium.manage_assembly` | — | — | guard_hold | — |
| close | held | closed | `condominium.manage_assembly` | condominium.assembly.closed | — | — | — |
| cancel | planned, convened | cancelled | `condominium.manage_assembly` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : closed, cancelled. Toute autre transition est interdite (409).

## Works

```mermaid
stateDiagram-v2
  [*] --> proposed
  proposed --> approved : approve
  approved --> in_progress : start
  in_progress --> done : finish
  proposed --> cancelled : cancel
  approved --> cancelled : cancel
  done --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| approve | proposed | approved | `condominium.manage_works` | condominium.works.approved | — | guard_approve_works | — |
| start | approved | in_progress | `condominium.manage_works` | — | — | — | — |
| finish | in_progress | done | `condominium.manage_works` | — | — | — | — |
| cancel | proposed, approved | cancelled | `condominium.manage_works` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : done, cancelled. Toute autre transition est interdite (409).
