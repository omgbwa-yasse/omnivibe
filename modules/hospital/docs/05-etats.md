# États — module hospital

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Bed

```mermaid
stateDiagram-v2
  [*] --> available
  cleaning --> available : clean
  available --> closed : close
  cleaning --> closed : close
  closed --> available : reopen
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| clean | cleaning | available | `hospital.change_bed` | — | — | — | — |
| close | available, cleaning | closed | `hospital.change_bed` | — | oui | — | — |
| reopen | closed | available | `hospital.change_bed` | — | — | — | — |

États finaux (objet verrouillé, archivable) : —. Toute autre transition est interdite (409).

## Encounter

```mermaid
stateDiagram-v2
  [*] --> open
  open --> closed : close
  closed --> billed : bill
  open --> cancelled : cancel
  billed --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| close | open | closed | `hospital.treat_encounter` | hospital.encounter.closed | — | guard_close | — |
| bill | closed | billed | `hospital.bill_encounter` | hospital.encounter.billed | — | guard_bill | effect_bill |
| cancel | open | cancelled | `hospital.change_encounter` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : billed, cancelled. Toute autre transition est interdite (409).

## Admission

```mermaid
stateDiagram-v2
  [*] --> admitted
  admitted --> discharged : discharge
  discharged --> billed : bill
  admitted --> cancelled : cancel
  billed --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| discharge | admitted | discharged | `hospital.treat_admission` | hospital.admission.discharged | — | — | effect_discharge |
| bill | discharged | billed | `hospital.bill_admission` | hospital.admission.billed | — | guard_bill | effect_bill |
| cancel | admitted | cancelled | `hospital.change_admission` | — | oui | — | effect_cancel_admission |

États finaux (objet verrouillé, archivable) : billed, cancelled. Toute autre transition est interdite (409).

## ImagingRequest

```mermaid
stateDiagram-v2
  [*] --> requested
  requested --> scheduled : schedule
  requested --> performed : perform
  scheduled --> performed : perform
  performed --> reported : report
  requested --> cancelled : cancel
  scheduled --> cancelled : cancel
  reported --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| schedule | requested | scheduled | `hospital.change_imagingrequest` | hospital.imaging.scheduled | — | — | — |
| perform | requested, scheduled | performed | `hospital.perform_imagingrequest` | hospital.imaging.performed | — | — | effect_perform |
| report | performed | reported | `hospital.report_imagingrequest` | hospital.imaging.reported | — | guard_report | — |
| cancel | requested, scheduled | cancelled | `hospital.change_imagingrequest` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : reported, cancelled. Toute autre transition est interdite (409).

## Surgery

```mermaid
stateDiagram-v2
  [*] --> planned
  planned --> in_progress : start
  in_progress --> done : finish
  planned --> cancelled : cancel
  done --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| start | planned | in_progress | `hospital.operate_surgery` | hospital.surgery.started | — | guard_start | — |
| finish | in_progress | done | `hospital.operate_surgery` | hospital.surgery.done | — | guard_finish | — |
| cancel | planned | cancelled | `hospital.change_surgery` | hospital.surgery.cancelled | oui | — | — |

États finaux (objet verrouillé, archivable) : done, cancelled. Toute autre transition est interdite (409).
