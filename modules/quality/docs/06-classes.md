# 38 Qualité — Classes

```mermaid
classDiagram
  class NcCategory { <<OmniReferenceModel>> code; labels; default_severity }
  class Process { UUID; code; name; kind; owner; unit; purpose; inputs; outputs; is_active }
  class QualityObjective { UUID; process; title; unit_label; direction; target; frequency; due_on; is_active }
  class ObjectiveMeasurement { UUID; objective; period_end; value; comment; recorded_by }
  class NonConformity { UUID; number; title; description; source; category; process; severity; status; detected_on; reporter; owner; customer; correction; disposition; analysis_method; causes_5m; root_cause; cancel_reason; closed_at; cost }
  class Action { UUID; number; kind; nonconformity; decision; title; description; owner; due_on; status; result; done_at; verified_by; verified_at; effective; verification_comment; task_id; last_reminded_on }
  class ManagementReview { UUID; title; held_on; period_start; period_end; participants; status; inputs; conclusions }
  class ReviewDecision { UUID; review; text; action }
  Process "1" --> "*" QualityObjective
  QualityObjective "1" --> "*" ObjectiveMeasurement
  NcCategory "1" --> "*" NonConformity
  Process "0..1" --> "*" NonConformity
  NonConformity "0..1" --> "*" Action
  ManagementReview "1" --> "*" ReviewDecision
  ReviewDecision "0..1" --> "1" Action
```

| Classe | Champ | Type | Obl. | Contraintes | Sensible |
|--------|-------|------|------|-------------|----------|
| Process | code | texte 20 | Oui | unique (entité, code) | — |
| Process | kind | management / realisation / support | Oui | — | — |
| Process | owner | User | Non | — | — |
| QualityObjective | direction | up / down | Oui | — | — |
| QualityObjective | frequency | monthly / quarterly / yearly | Oui | — | — |
| ObjectiveMeasurement | (objective, period_end) | | | unique | — |
| NonConformity | number | texte 30 | Oui | unique (entité, numéro) | — |
| NonConformity | source | internal / customer / supplier / audit / other | Oui | — | — |
| NonConformity | severity | minor / major / critical | Oui | — | — |
| NonConformity | customer | texte 200 | si source client | — | Personnelle (nom) |
| NonConformity | disposition | none / rework / concession / scrap / return | Non | — | — |
| NonConformity | causes_5m | liste (method, machine, manpower, material, environment, measurement) | Non | — | — |
| NonConformity | cost | décimal 14,2 | Non | ≥ 0 | — |
| Action | kind | corrective / preventive / improvement | Oui | corrective ⇒ NC | — |
| Action | effective | booléen | si vérifiée | — | — |
| ManagementReview | inputs | JSON | — | figé à la tenue | — |
