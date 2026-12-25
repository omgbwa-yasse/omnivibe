# 31 Dossiers RH — Classes et dictionnaire

40 classes en 4 sous-ensembles (`models/reference.py`, `employee.py`, `contract.py`, `career.py`, `operations.py`). Toutes héritent de `OmniModel` (UUID, `entity`, horodatage et auteurs).

```mermaid
classDiagram
  Entity <|-- Employee
  Employee "1" --> "*" Contract
  Employee "1" --> "*" Dependent
  Employee "1" --> "*" EmergencyContact
  Employee "1" --> "*" EmployeeDocument
  Employee "1" --> "*" CareerMovement
  Employee "1" --> "*" JobAssignment
  Employee "1" --> "*" Exit
  Employee "0..1" --> "1" User
  Contract "1" --> "*" ContractAmendment
  Contract "1" --> "*" ContractSuspension
  Contract --> ContractType
  Contract --> Job
  Contract --> PayGrade
  Contract --> Unit
  Contract --> "0..1" Contract : renewal_of
  Job --> JobFamily
  PayGrade --> CollectiveAgreement
  PayGrade --> "0..1" PayGrade : next_step
  Exit --> ExitReason
  ContractSuspension --> SuspensionReason
  EmployeeDocument --> DocumentType
  DocumentRequirement --> DocumentType
  ChecklistRun --> ChecklistTemplate
  ChecklistRun "1" --> "*" ChecklistItem
  ChecklistTemplate "1" --> "*" ChecklistTemplateItem
```

## Dictionnaire (champs principaux)

| Classe | Patron | Champs clés | Sensible |
|--------|--------|-------------|----------|
| ReferenceModel (abstrait) | T1, T6, T11 | code (unique par entité), name, is_system, is_active, order | — |
| ContractType | T1 | kind, has_end, max_duration_months, max_renewals, requires_visa | — |
| PayGrade | T1 | agreement, category, step, minimum_salary, currency, effective_from, next_step, next_step_after_months | — |
| ExitReason | T1 | requires_notice, requires_motive, severance_eligible, allowed_when_protected, is_dismissal | — |
| DocumentType | T1, T12 | has_expiry, confidential | — |
| MetadataDefinition | T2 | code, data_type, options, required | — |
| Employee | T2, T10 | number, status, identité, unit, job, hired_on, seniority_from, left_on, user, metadata, tags, archived_at, anonymized_at | `SENSITIVE_FIELDS` : n° de sécurité sociale, pièce d'identité, banque, adresse, santé… |
| Dependent | — | relation, birth_date, in_charge, at_school | Oui |
| Contract | T4, T8 | number, status, type, dates, job, unit, salary, currency, weekly_hours, probation_*, renewal_of, file | salaire |
| ContractAmendment | T4 | kind, status, effective_on, changes, retroactive, movement_id | salaire |
| CareerMovement | T4 | kind, status, effective_on, previous (JSON), target, system_proposal | — |
| JobAssignment | T10 | kind (primary, acting, secondment), starts_on, ends_on | — |
| Exit | T4 | reason, status, notified_on, effective_on, notice_days, motive | motif |
| EmployeeDocument | T12 | type, file, number, expires_on, status | selon type |
| HrScope | T10 | user, units délégués | — |
| RegisterSnapshot | T6 | period, rows, hash | — immuable |
| AlertSent | T11 | kind, object_id, key (unique) | — |
