# États — module construction

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Site

```mermaid
stateDiagram-v2
  [*] --> planned
  planned --> in_progress : start
  in_progress --> suspended : suspend
  suspended --> in_progress : resume
  in_progress --> received : receive
  received --> closed : close
  closed --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| start | planned | in_progress | `construction.manage_site` | construction.site.started | — | guard_start | — |
| suspend | in_progress | suspended | `construction.manage_site` | construction.site.suspended | oui | — | — |
| resume | suspended | in_progress | `construction.manage_site` | — | — | — | — |
| receive | in_progress | received | `construction.accept_site` | construction.site.received | — | — | effect_receive |
| close | received | closed | `construction.accept_site` | construction.site.closed | — | guard_close | — |

États finaux (objet verrouillé, archivable) : closed. Toute autre transition est interdite (409).

## Estimate

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> sent : send
  sent --> accepted : accept
  sent --> refused : refuse
  accepted --> [*]
  refused --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| send | draft | sent | `construction.change_estimate` | construction.estimate.sent | — | guard_send | — |
| accept | sent | accepted | `construction.accept_estimate` | construction.estimate.accepted | — | — | effect_accept |
| refuse | sent | refused | `construction.accept_estimate` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : accepted, refused. Toute autre transition est interdite (409).

## ProgressStatement

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> validated : validate
  validated --> invoiced : invoice
  invoiced --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| validate | draft | validated | `construction.validate_progressstatement` | construction.statement.validated | — | guard_validate_statement | — |
| invoice | validated | invoiced | `construction.invoice_progressstatement` | construction.statement.invoiced | — | — | effect_invoice_statement |

États finaux (objet verrouillé, archivable) : invoiced. Toute autre transition est interdite (409).

## Subcontract

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> active : activate
  active --> completed : complete
  draft --> terminated : terminate
  active --> terminated : terminate
  completed --> [*]
  terminated --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| activate | draft | active | `construction.manage_subcontract` | construction.subcontract.activated | — | guard_subcontract | — |
| complete | active | completed | `construction.manage_subcontract` | — | — | — | — |
| terminate | draft, active | terminated | `construction.manage_subcontract` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : completed, terminated. Toute autre transition est interdite (409).
