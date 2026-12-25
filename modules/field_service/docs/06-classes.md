# 77 Interventions terrain — Classes

```mermaid
classDiagram
  class Contact { <<module 9>> }
  class ServiceType { <<OmniReferenceModel>> prefix; kind; duration_minutes; skill; requires_signature; checklist }
  class FailureReason { <<OmniReferenceModel>> }
  class Technician { UUID; user; unit; skills; color; is_active }
  class ServiceSite { UUID; customer; name; address; city; latitude; longitude; access_notes; phone; is_active }
  class Intervention { UUID; number; customer; site; type; title; description; priority; status; requester; technician; wanted_by; scheduled_start; scheduled_end; travel_started_at; arrived_at; arrival_lat; arrival_lng; arrived_far; finished_at; report; checklist_answers; signed_by; signature_image; signed_at; customer_absent_reason; report_hash; attempts; billable; travel_minutes; work_minutes; cancel_reason; closed_at }
  class InterventionPart { UUID; intervention; label; quantity; unit_cost }
  class Visit { UUID; intervention; technician; scheduled_start; outcome; reason; comment; at }
  Contact "1" --> "*" ServiceSite
  Contact "1" --> "*" Intervention
  ServiceSite "1" --> "*" Intervention
  ServiceType "1" --> "*" Intervention
  Technician ..> Intervention : technician (User)
  Intervention "1" --> "*" InterventionPart
  Intervention "1" --> "*" Visit
  FailureReason "1" --> "*" Visit
```

| Classe | Champ | Type | Contraintes | Sensible |
|--------|-------|------|-------------|----------|
| ServiceType | prefix | texte 6 | majuscules | — |
| ServiceType | checklist | JSON | liste de {key, label, kind, required} | — |
| Technician | user | User | unique par entité | — |
| Technician | skills | liste de textes | — | — |
| ServiceSite | latitude, longitude | décimal 9,6 | −90..90, −180..180 | Personnelle (localisation) |
| ServiceSite | phone, address, access_notes | texte | — | Personnelles (RG10) |
| Intervention | number | texte 30 | unique (entité, numéro) | — |
| Intervention | priority | low / normal / high / urgent | — | — |
| Intervention | scheduled_end | date-heure | > scheduled_start | — |
| Intervention | arrival_lat, arrival_lng | décimal | — | Localisation du technicien au pointage |
| Intervention | signature_image | texte (data URL PNG) | ≤ 200 Ko | Personnelle |
| Intervention | report_hash | texte 64 | SHA-256 | — |
| InterventionPart | quantity | décimal 12,3 | > 0 | — |
| InterventionPart | unit_cost | décimal 14,2 | ≥ 0 | — |
| Visit | outcome | failed / done | historique des passages | — |
