# 118 Audit interne — Classes

```mermaid
classDiagram
  class AuditType { code; labels; prefix; standard; checklist[] ; is_active }
  class AuditableArea { code; labels; unit; owner; risk; cycle_months; last_audit_on; description; is_active }
  class AuditPlan { UUID; year; title; status; approved_by; approved_at; notes }
  class Audit { UUID; number; plan; type; area; unit; title; objectives; scope; criteria; lead; team; auditee; planned_start; planned_end; started_on; drafted_on; response_due_on; issued_on; closed_on; status; opinion; conclusion; cancel_reason; last_reminder }
  class ChecklistItem { UUID; audit; order; question; reference; result; notes; tested_by; tested_at }
  class Finding { UUID; audit; ref; title; condition; criteria; cause; effect; severity; recommendation; test_item; agreed; response; response_by; response_at; nc_reference }
  class AuditAction { UUID; finding; description; owner; due_on; status; implemented_on; evidence; verified_by; verified_on; review_note; last_reminder }
  class AuditNote { UUID; audit; author; at; text; automatic }
  AuditType "1" --> "*" Audit
  AuditableArea "0..1" --> "*" Audit
  AuditPlan "0..1" --> "*" Audit
  Audit "1" --> "*" ChecklistItem
  Audit "1" --> "*" Finding
  ChecklistItem "0..1" --> "*" Finding : test_item
  Finding "1" --> "*" AuditAction
  Audit "1" --> "*" AuditNote
```

## Dictionnaire
| Classe | Champ | Type | Contraintes | Patron / remarque |
|--------|-------|------|-------------|-------------------|
| AuditType | prefix | texte ≤ 6 | majuscules, alphanumérique | T1 |
| AuditType | checklist | liste JSON de textes | ≤ 100 questions | programme type |
| AuditableArea | risk | low / medium / high / critical | — | T1, T11 |
| AuditableArea | cycle_months | entier | vide = P07 | — |
| AuditPlan | year | entier | unique par entité | RG10 |
| Audit | number | texte | unique par entité | RG01 |
| Audit | status | planned / fieldwork / reporting / issued / closed / cancelled | — | services seulement |
| Audit | opinion | satisfactory / needs_improvement / unsatisfactory | obligatoire au rapport provisoire | — |
| Audit | team | M2M utilisateurs | RG02, RG03 | — |
| Audit | unit | FK Unit | droits par unité | T10 |
| ChecklistItem | result | pending / conform / nonconform / observation / na | — | document de travail (RG11) |
| ChecklistItem | notes | texte | — | **sensible** : réservé à l'équipe |
| Finding | ref | texte « F1 » | unique par mission | RG06 |
| Finding | severity | major / minor / observation / opportunity | — | — |
| Finding | agreed | booléen ou vide | vide = pas de réponse | RG07 |
| Finding | nc_reference | texte | numéro de la non-conformité Qualité | F13 |
| AuditAction | status | open / implemented / verified | — | — |
| AuditNote | text | texte | — | journal |

Tous les objets héritent de `OmniModel` (UUID, entité, auteur, dates) ou de `OmniReferenceModel` (code, libellés, ordre, actif).
