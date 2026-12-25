# États — module museum

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## MuseumObject

```mermaid
stateDiagram-v2
  [*] --> entered
  entered --> accessioned : accession
  entered --> returned : return_to_owner
  borrowed --> returned : return_to_owner
  accessioned --> deaccessioned : deaccession
  returned --> [*]
  deaccessioned --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| accession | entered | accessioned | `museum.accession_museumobject` | museum.object.accessioned | — | guard_accession | — |
| return_to_owner | entered, borrowed | returned | `museum.change_museumobject` | — | oui | — | — |
| deaccession | accessioned | deaccessioned | `museum.deaccession_museumobject` | museum.object.deaccessioned | oui | guard_deaccession | — |

États finaux (objet verrouillé, archivable) : returned, deaccessioned. Toute autre transition est interdite (409).

## Loan

```mermaid
stateDiagram-v2
  [*] --> requested
  requested --> approved : approve
  requested --> refused : refuse
  approved --> active : start
  active --> returned : return
  returned --> [*]
  refused --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| approve | requested | approved | `museum.approve_loan` | — | — | guard_approve_loan | — |
| refuse | requested | refused | `museum.approve_loan` | — | oui | — | — |
| start | approved | active | `museum.change_loan` | museum.loan.started | — | guard_start_loan | effect_start_loan |
| return | active | returned | `museum.change_loan` | museum.loan.returned | — | — | effect_return_loan |

États finaux (objet verrouillé, archivable) : returned, refused. Toute autre transition est interdite (409).
