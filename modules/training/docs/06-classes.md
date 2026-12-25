# 129 Formation et compétences — Étape 6 : classes et dictionnaire

```mermaid
classDiagram
  class SkillScale { code; name }
  class SkillLevel { rank; name }
  class SkillFamily { code; name }
  class Skill { code; name; external_uri }
  class JobSkillRequirement { level; critical }
  class SkillAssessment { level; source; status; assessed_on }
  class EmployeeSkill { level; assessed_on }
  class CourseCategory { code; color }
  class Provider { accreditation_number; accreditation_until }
  class Trainer { name }
  class EvaluationForm { kind }
  class EvaluationQuestion { code; text; kind }
  class QualificationType { validity_months; notice_days; blocking; verify }
  class Course { modality; hours; cost_per_participant; attendance_threshold; pass_mark; visible }
  class CourseSkill { level }
  class Qualification { obtained_on; expires_on; status; proof }
  class TrainingPlan { year; status; budget }
  class PlanLine { seats; budget }
  class TrainingNeed { origin; status; priority }
  class Session { number; starts_on; ends_on; capacity_min; capacity_max; status }
  class SessionSlot { date; part; hours }
  class Enrollment { status; attendance_rate; score; hours }
  class SlotAttendance { status }
  class SessionCost { nature; planned; actual; funded }
  class Evaluation { kind; answers; average }
  class Certificate { number; content_hash }
  class DevelopmentPlan { title; status }
  class DevelopmentAction { kind; label; status }
  SkillScale "1" *-- "*" SkillLevel
  SkillFamily --> SkillScale
  Skill --> SkillFamily
  JobSkillRequirement --> Job
  JobSkillRequirement --> Skill
  SkillAssessment --> Employee
  EmployeeSkill --> Employee
  EmployeeSkill --> SkillAssessment
  Course --> CourseCategory
  Course --> Provider
  Course --> QualificationType
  Course "1" *-- "*" CourseSkill
  QualificationType --> Job : required_for_jobs
  Qualification --> QualificationType
  Qualification --> Employee
  TrainingPlan "1" *-- "*" PlanLine
  TrainingNeed --> PlanLine
  Session --> Course
  Session --> PlanLine
  Session "*" -- "*" Trainer
  Session "1" *-- "*" SessionSlot
  Session "1" *-- "*" Enrollment
  Enrollment --> Employee
  Enrollment --> TrainingNeed
  Enrollment "1" *-- "*" SlotAttendance
  Session "1" *-- "*" SessionCost
  Enrollment "1" *-- "*" Evaluation
  Enrollment "1" -- "0..1" Certificate
  DevelopmentPlan "1" *-- "*" DevelopmentAction
```

28 classes (`models.py`). `Employee` et `Job` viennent du module 31.

| Classe | Patron | Sensible | Notes |
|--------|--------|----------|-------|
| SkillScale, SkillFamily, Skill, CourseCategory, Provider, EvaluationForm, Course | T1, T6, T11 | — | Code unique par entité (RG01), archivés si utilisés |
| QualificationType | T1, T6 | — | `verify` tant que la durée n'est pas confirmée (C06) ; `blocking` lu par 78 |
| SkillAssessment, EmployeeSkill | Historique | Évaluations | Niveau courant = dernière évaluation validée (RG03) |
| Qualification | Preuve | — | Échéance figée à la délivrance (RG07) ; jamais supprimée |
| TrainingNeed | T4 | — | Circuit D5 |
| Session, Enrollment, SlotAttendance | T4 | Note | Émargement par demi-journée |
| Evaluation | — | **Réponses** | Anonymes dans les rapports si P08 |
| Certificate | T8 simplifié | — | Numéro sans trou, empreinte SHA-256 |
