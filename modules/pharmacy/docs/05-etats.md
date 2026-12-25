# États — module pharmacy

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Prescription

```mermaid
stateDiagram-v2
  [*] --> received
  received --> cancelled : cancel
  partial --> dispensed : close
  dispensed --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| cancel | received | cancelled | `pharmacy.change_prescription` | — | oui | — | — |
| close | partial | dispensed | `pharmacy.change_prescription` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : dispensed, cancelled. Toute autre transition est interdite (409).

## Dispensation

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> done : dispense
  draft --> cancelled : cancel
  done --> [*]
  cancelled --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| dispense | draft | done | `pharmacy.dispense_dispensation` | pharmacy.dispensation.done | — | guard_dispense | effect_dispense |
| cancel | draft | cancelled | `pharmacy.change_dispensation` | — | oui | — | — |

États finaux (objet verrouillé, archivable) : done, cancelled. Toute autre transition est interdite (409).
