# 106 — University (`university`)

Module 106 Université (LMD): faculties, programs (licence, master, doctorat), semesters, teaching units
(UE) with ECTS credits, pedagogical registrations, exam sessions (normal, resit), results, diplomas.
Students are the 42 École `Student` records.

**Dépend de** : school  
**Version** : 0.1.0

## Objets

| Classe | Champs |
|---|---|
| `Faculty` | code, name |
| `Program` | faculty, code, name, degree, semesters, credits_required |
| `TeachingUnit` | program, code, name, semester, credits, coefficient, mandatory, continuous_weight |
| `AcademicRegistration` | student, program, academic_year, level, state |
| `UnitRegistration` | registration, unit, continuous_score, final_score, result, credits_earned |
| `ExamSession` | program, academic_year, semester, kind, start_date, deliberated |
| `ExamMark` | session, unit_registration, score, absent |
| `Diploma` | student, program, number, awarded_on, credits, mention, average |

## Règles de gestion

Module 106 Université (LMD).

RG01 one administrative registration per student, program and year; RG02 pedagogical registration only to
the program's UEs, credits per semester ≤ P01; RG03 a UE final score = continuous × w + exam × (1 − w);
the resit mark replaces the first-session exam mark when better; RG04 a UE is validated when the final
score ≥ P02; RG05 compensation (P03): failed UEs of a semester are compensated when the semester average
(weighted by coefficients) ≥ P02 and no UE is under 7/20 (eliminatory mark); RG06 credits are capitalised;
RG07 the diploma is awarded when earned credits ≥ program credits; honours from the overall average
(≥16 Très bien, ≥14 Bien, ≥12 Assez bien, else Passable).

## Services (interface publique)

- `register()`
- `earned_credits()`
- `register_units()`
- `record_marks()` — `marks` = {unit_registration_id: score | None (absent)}; `continuous` the same for CC marks.
- `unit_final()`
- `deliberate()`
- `overall_average()`
- `award_diploma()`
- `transcript()`

## Paramètres

- **P01** `lmd.max_credits_per_semester` (integer, défaut `36`)
- **P02** `lmd.pass_mark` (decimal, défaut `10`)
- **P03** `lmd.compensation` (boolean, défaut `True`)
- **P04** `numbering.diploma_pattern` (template, défaut `DIP-{ENTITY}-{YYYY}-{SEQ:5}`)

## Droits

- `university.operate` : Exécuter les opérations métier du module (transitions, encaissements, clôtures)
- `university.view` : Consulter les données du module
- `university.manage` : Créer et modifier les fiches et référentiels du module

## Événements émis

- `university.units_registered`
- `university.unit_validated`
- `university.diploma_awarded`

## API

CRUD sur `/api/v1/university/<objet>s` pour chaque classe (lecture `university.view`, écriture `university.manage` ; états, numéros et montants calculés non modifiables).

- `POST /api/v1/university/<AcademicRegistration>/<id>/register-units` (`university.operate`)
- `POST /api/v1/university/<AcademicRegistration>/<id>/transcript` (`university.operate`)
- `POST /api/v1/university/<AcademicRegistration>/<id>/award-diploma` (`university.operate`)
- `POST /api/v1/university/<ExamSession>/<id>/marks` (`university.operate`)
- `POST /api/v1/university/<ExamSession>/<id>/deliberate` (`university.operate`)

## Tests

`modules/university/tests/test_services.py`
