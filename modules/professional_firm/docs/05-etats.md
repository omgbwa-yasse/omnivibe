# États — module professional_firm

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Matter

```mermaid
stateDiagram-v2
  [*] --> intake
  intake --> open : open
  open --> suspended : suspend
  suspended --> open : resume
  open --> closed : close
  suspended --> closed : close
  closed --> archived : archive
  archived --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| open | intake | open | `professional_firm.open_matter` | professional_firm.matter.opened | — | guard_open | — |
| suspend | open | suspended | `professional_firm.change_matter` | — | oui | — | — |
| resume | suspended | open | `professional_firm.change_matter` | — | — | — | — |
| close | open, suspended | closed | `professional_firm.close_matter` | professional_firm.matter.closed | — | guard_close | — |
| archive | closed | archived | `professional_firm.close_matter` | — | — | — | — |

États finaux (objet verrouillé, archivable) : archived. Toute autre transition est interdite (409).

## EngagementLetter

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> sent : send
  draft --> signed : sign
  sent --> signed : sign
  signed --> terminated : terminate
  terminated --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| send | draft | sent | `professional_firm.change_engagementletter` | — | — | — | — |
| sign | draft, sent | signed | `professional_firm.change_engagementletter` | professional_firm.engagement.signed | — | guard_sign_letter | — |
| terminate | signed | terminated | `professional_firm.change_engagementletter` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : terminated. Toute autre transition est interdite (409).

## ClientCheck

```mermaid
stateDiagram-v2
  [*] --> pending
  pending --> approved : approve
  pending --> refused : refuse
  refused --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| approve | pending | approved | `professional_firm.change_clientcheck` | professional_firm.client.identified | — | guard_approve_check | — |
| refuse | pending | refused | `professional_firm.change_clientcheck` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : refused. Toute autre transition est interdite (409).

## TimeEntry

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> approved : approve
  draft --> written_off : write_off
  approved --> written_off : write_off
  billed --> [*]
  written_off --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| approve | draft | approved | `professional_firm.approve_timeentry` | — | — | guard_approve_time | — |
| write_off | draft, approved | written_off | `professional_firm.approve_timeentry` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : billed, written_off. Toute autre transition est interdite (409).

## Bill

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
| issue | draft | issued | `professional_firm.issue_bill` | professional_firm.bill.issued | — | guard_issue | effect_issue |
| cancel | draft | cancelled | `professional_firm.change_bill` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : issued, cancelled. Toute autre transition est interdite (409).
