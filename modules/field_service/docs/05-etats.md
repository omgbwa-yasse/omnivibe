# 77 Interventions terrain — États

```mermaid
stateDiagram-v2
  [*] --> requested : request_intervention
  requested --> scheduled : schedule_intervention
  scheduled --> scheduled : schedule_intervention (replanifier)
  scheduled --> travelling : start_travel
  scheduled --> on_site : arrive
  travelling --> on_site : arrive
  on_site --> done : complete_intervention
  scheduled --> requested : fail_visit
  travelling --> requested : fail_visit
  on_site --> requested : fail_visit
  done --> closed : validate_intervention
  requested --> cancelled : cancel_intervention
  scheduled --> cancelled : cancel_intervention
  travelling --> cancelled : cancel_intervention
  on_site --> cancelled : cancel_intervention
```

| De | Vers | Déclencheur | Permission | Règle |
|----|------|-------------|------------|-------|
| — | requested | request_intervention | field_service.request | RG01 |
| requested, scheduled | scheduled | schedule_intervention | dispatch | RG02, RG03, RG11 |
| scheduled | travelling | start_travel | technicien affecté | — |
| scheduled, travelling | on_site | arrive | technicien affecté | RG09 |
| on_site | done | complete_intervention | technicien affecté | RG04, RG05 |
| scheduled, travelling, on_site | requested | fail_visit | technicien affecté ou dispatch | RG07 |
| done | closed | validate_intervention | dispatch | RG06 |
| ≠ done, closed, cancelled | cancelled | cancel_intervention | dispatch | motif |

Interdit : terminer sans être sur site ; modifier une intervention terminée (sauf validation) ou validée ; un technicien ne fait jamais avancer l'intervention d'un autre.
