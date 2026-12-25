# 34 Recrutement — Étape 6 : diagramme de classes et dictionnaire

25 classes (`modules/recruitment/models.py`). Objets communs réutilisés : `hr.Job`, `hr.Employee`, `core.Unit`, `core.Entity`, utilisateurs. Aucun objet commun dupliqué : le candidat n'est pas un `contacts.Party` (données soumises à conservation limitée, anonymisables, cf. D4).

```mermaid
classDiagram
  class Requisition { number; status; headcount; salary; out_of_plan; wanted_on }
  class Opening { number; status; title; deadline; headcount; internal }
  class OpeningStage { name; role; order }
  class Candidate { last_name; first_names; email; phone; last_activity_at; anonymized_at }
  class Application { status; internal; moved_at; closed_at }
  class StageMove { status; comment; at }
  class Interview { starts_at; minutes; mode; status; report }
  class Evaluation { recommendation; overall; submitted_at }
  class JobOffer { status; salary; start_on; respond_by; needs_approval }
  Requisition --> Job
  Requisition --> Unit
  Requisition --> RequisitionReason
  Opening --> Requisition
  Opening --> Scorecard
  Opening "1" *-- "n" OpeningStage
  Opening --> User : panel (n)
  PipelineTemplate "1" *-- "n" PipelineStage
  Candidate "1" *-- "n" CandidateDocument
  Candidate "1" *-- "n" Consent
  Candidate --> Employee : interne
  Application --> Candidate
  Application --> Opening
  Application --> OpeningStage
  Application --> Source
  Application --> RejectionReason
  Application "1" *-- "n" StageMove
  Application "1" *-- "n" ApplicationComment
  Application "1" *-- "n" Interview
  Interview "1" *-- "n" InterviewPanelist
  Application "1" *-- "n" Evaluation
  Evaluation "1" *-- "n" EvaluationScore
  EvaluationScore --> ScorecardCriterion
  Scorecard "1" *-- "n" ScorecardCriterion
  Application "1" *-- "n" JobOffer
  TalentPool "1" *-- "n" PoolMember
  PoolMember --> Candidate
  Candidate "1" *-- "n" CandidateMessage
  CandidateMessage --> MessageTemplate
```

## Dictionnaire (champs notables)

| Classe | Champ | Type | Contraintes | Sensible | Patron |
|--------|-------|------|-------------|----------|--------|
| Référentiels (RequisitionReason, Source, RejectionReason, PipelineTemplate, Scorecard, MessageTemplate, TalentPool) | code, name, is_system, is_active, order | — | code unique par entité | — | T6, T11 |
| PipelineStage / OpeningStage | role | screening, interview, test, offer, hired | 1 offer, 1 hired en dernier (RG03) | — | T1 |
| ScorecardCriterion | weight | entier | 1–5 (contrainte base) | — | — |
| Requisition | number | texte | séquence P01a | — | — |
| Requisition | salary | décimal + devise | ≥ 0 | Oui (salaire) | — |
| Requisition | requested_by / validated_by / decided_by | utilisateur | RG02 | — | — |
| Opening | panel | n utilisateurs | personnes de l'entité | — | — |
| Opening | scorecard | FK | même entité | — | — |
| Candidate | email, phone, phone_key | texte | RG04 (email insensible à la casse, 9 derniers chiffres) | Oui | T12 (pièces) |
| Candidate | last_activity_at, anonymized_at | horodatage | RG05 | — | — |
| CandidateDocument | file, size | fichier | P06 | Oui | T12 |
| Consent | scope, given_on, months | — | application / pool | — | — |
| Application | status | open, rejected, withdrawn, transferred, hired | 1 ouverte par candidat × offre (contrainte base, RG06) | — | — |
| StageMove | from_stage, to_stage, status, by, at | — | jamais supprimé | — | T4 |
| Interview | starts_at, minutes, mode, status | — | modifiable si planned | — | — |
| Evaluation | overall | décimal 2 | RG09 ; une par évaluateur × candidature | Oui (avis) | — |
| EvaluationScore | score | entier | 1–5 (contrainte base) | Oui | — |
| JobOffer | salary, start_on, respond_by, needs_approval, approved_by | — | D3, SoD1 | Oui | — |
| CandidateMessage | subject, body, status | queued, sent | — | Oui | — |

Aucun champ d'âge, de sexe, de situation familiale, de nationalité ou de religion (N3) : ces données ne sont saisies qu'à l'embauche, et sont stockées dans le dossier salarié du module 31.
