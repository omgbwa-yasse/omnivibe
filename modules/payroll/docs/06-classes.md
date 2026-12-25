# 32 Paie — Étape 6 : classes et dictionnaire

```mermaid
classDiagram
  class PayItem { code; name; kind; order; printable; rounding; is_system }
  class PayItemVersion { valid_from; valid_to; base; rate; amount; employer_rate; employer_amount; bases; accounts; source; verify }
  class Base { code; ceiling_constant }
  class Constant { code; unit }
  class ConstantValue { valid_from; value; source; verify }
  class Scale { code; mode }
  class ScaleVersion { valid_from; source; verify }
  class ScaleBracket { lower; upper; rate; amount }
  class PayProfile { code }
  class PayProfileItem
  class SalaryGrid { code }
  class GridCell { category; step; amount; valid_from }
  class Agency { code; employer_number }
  class DeclarationType { code; periodicity; due_day; columns }
  class EmployerRegistration { social_number; tax_id; family_regime; risk_class }
  class PayrollFile { payment_method }
  class FixedElement { quantity; rate; amount; valid_from; valid_to }
  class PayPeriod { starts_on; ends_on; payment_date; status }
  class VariableElement { quantity; rate; amount; source }
  class Payslip { number; kind; paid_days; gross; deductions; net; employer_charges; bases; content_hash }
  class PayslipLine { code; base; quantity; rate; amount; employer_amount; trace }
  class PayAnomaly { code; blocking; message; note }
  class Recall { reason; differences }
  class Declaration { due_on; columns; rows; totals; filed_at }
  PayItem "1" *-- "*" PayItemVersion
  PayItem --> Agency
  Constant "1" *-- "*" ConstantValue
  Scale "1" *-- "*" ScaleVersion
  ScaleVersion "1" *-- "*" ScaleBracket
  PayProfile "1" *-- "*" PayProfileItem
  PayProfileItem --> PayItem
  SalaryGrid "1" *-- "*" GridCell
  PayrollFile --> Employee
  PayrollFile --> PayProfile
  FixedElement --> Employee
  FixedElement --> PayItem
  PayPeriod "1" *-- "*" VariableElement
  VariableElement --> PayItem
  VariableElement --> Recall
  PayPeriod "1" *-- "*" Payslip
  Payslip --> Employee
  Payslip "1" *-- "*" PayslipLine
  Payslip "1" *-- "*" PayAnomaly
  Recall --> PayPeriod : origin / target
  PayPeriod "1" *-- "*" Declaration
  Declaration --> DeclarationType
```

24 classes concrètes et 2 abstraites (`ReferenceModel`, `Validity`) ; les cumuls annuels sont calculés à la demande. `Employee` vient du module 31 et n'est pas dupliqué ; les données du contrat (salaire, catégorie, horaire) sont lues par `hr.interface.situation` et copiées dans `Payslip.situation` pour garder la preuve du calcul.

| Classe | Patron | Champs sensibles | Notes |
|--------|--------|------------------|-------|
| PayItem, Base, Constant, Scale, PayProfile, SalaryGrid, Agency, DeclarationType | T1, T6, T11 | — | `is_system` = livré par le pack, non supprimable |
| PayItemVersion, ConstantValue, ScaleVersion, GridCell | Version datée | — | `source` obligatoire, `verify` pour les valeurs à confirmer |
| EmployerRegistration | Configuration | — | Une par entité (C04) |
| PayrollFile, FixedElement | Dossier employé | Montants | Visible avec `payroll.view` seulement |
| PayPeriod | Cycle de vie (05) | — | Unique par entité et mois |
| VariableElement | T4 (source tracée) | Montants | Sources : saisie, import, présences, planning, rappel |
| Payslip, PayslipLine | T6, T8 (empreinte) | **Tous les montants** | Figés à la clôture ; `trace` = version et valeurs utilisées |
| PayAnomaly | — | — | A01–A08 |
| Recall | T4 | Montants | Différences par rubrique |
| Declaration | Figée | Montants | Lignes par salarié et totaux |

Index et contraintes : `Payslip(period, employee)` unique ; `PayPeriod(entity, starts_on)` unique ; `VariableElement(period, employee)` indexé ; versions uniques par date d'effet.
