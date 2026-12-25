# États — module historical_archives

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## DescriptionUnit

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> validated : validate
  validated --> published : publish
  withdrawn --> published : publish
  published --> withdrawn : withdraw
  validated --> draft : reopen
  withdrawn --> draft : reopen
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| validate | draft | validated | `historical_archives.validate_descriptionunit` | — | — | guard_validate_unit | — |
| publish | validated, withdrawn | published | `historical_archives.publish_descriptionunit` | historical_archives.unit.published | — | guard_publish | — |
| withdraw | published | withdrawn | `historical_archives.publish_descriptionunit` | historical_archives.unit.withdrawn | oui | guard_withdraw | — |
| reopen | validated, withdrawn | draft | `historical_archives.validate_descriptionunit` | — | — | — | — |

États finaux (objet verrouillé, archivable) : —. Toute autre transition est interdite (409).

## Accession

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> received : receive
  received --> processed : process
  draft --> refused : refuse
  received --> refused : refuse
  processed --> [*]
  refused --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| receive | draft | received | `historical_archives.change_accession` | historical_archives.accession.received | — | — | — |
| process | received | processed | `historical_archives.process_accession` | historical_archives.accession.processed | — | guard_process_accession | — |
| refuse | draft, received | refused | `historical_archives.process_accession` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : processed, refused. Toute autre transition est interdite (409).

## TransferSlip

```mermaid
stateDiagram-v2
  [*] --> proposed
  proposed --> received : receive
  received --> checked : check
  checked --> accepted : accept
  accepted --> integrated : integrate
  proposed --> refused : refuse
  received --> refused : refuse
  checked --> refused : refuse
  integrated --> [*]
  refused --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| receive | proposed | received | `historical_archives.receive_transferslip` | historical_archives.transfer.received | — | guard_receive_slip | — |
| check | received | checked | `historical_archives.receive_transferslip` | historical_archives.transfer.checked | — | — | effect_check_slip |
| accept | checked | accepted | `historical_archives.accept_transferslip` | historical_archives.transfer.accepted | — | guard_accept_slip | — |
| integrate | accepted | integrated | `historical_archives.accept_transferslip` | historical_archives.transfer.integrated | — | guard_integrate_slip | effect_integrate_slip |
| refuse | proposed, received, checked | refused | `historical_archives.accept_transferslip` | historical_archives.transfer.refused | oui | — | — |

États finaux (objet verrouillé, archivable) : integrated, refused. Toute autre transition est interdite (409).

## Weeding

```mermaid
stateDiagram-v2
  [*] --> proposed
  proposed --> approved : approve
  approved --> done : destroy
  proposed --> rejected : reject
  approved --> rejected : reject
  done --> [*]
  rejected --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| approve | proposed | approved | `historical_archives.approve_weeding` | — | — | guard_approve_weeding | — |
| destroy | approved | done | `historical_archives.change_weeding` | historical_archives.weeding.done | — | — | — |
| reject | proposed, approved | rejected | `historical_archives.approve_weeding` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : done, rejected. Toute autre transition est interdite (409).

## PreservationAction

```mermaid
stateDiagram-v2
  [*] --> planned
  planned --> done : complete
  failed --> done : complete
  planned --> failed : fail
  planned --> cancelled : cancel
  failed --> cancelled : cancel
  done --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| complete | planned, failed | done | `historical_archives.change_preservationaction` | historical_archives.preservation.done | — | guard_complete_preservation | — |
| fail | planned | failed | `historical_archives.change_preservationaction` | — | oui | — | — |
| cancel | planned, failed | cancelled | `historical_archives.change_preservationaction` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : done, cancelled. Toute autre transition est interdite (409).

## Treatment

```mermaid
stateDiagram-v2
  [*] --> planned
  planned --> in_progress : start
  in_progress --> done : finish
  planned --> cancelled : cancel
  in_progress --> cancelled : cancel
  done --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| start | planned | in_progress | `historical_archives.change_treatment` | — | — | — | effect_start_treatment |
| finish | in_progress | done | `historical_archives.change_treatment` | historical_archives.treatment.done | — | — | effect_finish_treatment |
| cancel | planned, in_progress | cancelled | `historical_archives.change_treatment` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : done, cancelled. Toute autre transition est interdite (409).

## ExhibitionLoan

```mermaid
stateDiagram-v2
  [*] --> requested
  requested --> approved : approve
  approved --> out : send
  out --> returned : receive_back
  requested --> refused : refuse
  approved --> refused : refuse
  returned --> [*]
  refused --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| approve | requested | approved | `historical_archives.approve_exhibitionloan` | — | — | — | — |
| send | approved | out | `historical_archives.change_exhibitionloan` | historical_archives.loan.out | — | guard_send_loan | — |
| receive_back | out | returned | `historical_archives.change_exhibitionloan` | historical_archives.loan.returned | — | — | effect_return_loan |
| refuse | requested, approved | refused | `historical_archives.approve_exhibitionloan` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : returned, refused. Toute autre transition est interdite (409).

## Reader

```mermaid
stateDiagram-v2
  [*] --> active
  active --> suspended : suspend
  suspended --> active : reactivate
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| suspend | active | suspended | `historical_archives.change_reader` | — | oui | — | — |
| reactivate | suspended | active | `historical_archives.change_reader` | — | — | — | — |

États finaux (objet verrouillé, archivable) : —. Toute autre transition est interdite (409).

## ReadingRequest

```mermaid
stateDiagram-v2
  [*] --> requested
  requested --> approved : approve
  approved --> delivered : deliver
  delivered --> returned : receive_back
  requested --> refused : refuse
  requested --> cancelled : cancel
  approved --> cancelled : cancel
  returned --> [*]
  refused --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| approve | requested | approved | `historical_archives.serve_readingrequest` | — | — | guard_approve_request | — |
| deliver | approved | delivered | `historical_archives.serve_readingrequest` | historical_archives.reading.delivered | — | — | effect_deliver |
| receive_back | delivered | returned | `historical_archives.serve_readingrequest` | historical_archives.reading.returned | — | — | effect_return |
| refuse | requested | refused | `historical_archives.serve_readingrequest` | — | oui | — | — |
| cancel | requested, approved | cancelled | `historical_archives.change_readingrequest` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : returned, refused, cancelled. Toute autre transition est interdite (409).

## ReproductionOrder

```mermaid
stateDiagram-v2
  [*] --> requested
  requested --> done : deliver
  requested --> refused : refuse
  done --> [*]
  refused --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| deliver | requested | done | `historical_archives.serve_reproductionorder` | — | — | — | — |
| refuse | requested | refused | `historical_archives.serve_reproductionorder` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : done, refused. Toute autre transition est interdite (409).
