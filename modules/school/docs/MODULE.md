# 42 — School (`school`)

Module 42 École: school years, levels, classes, subjects, students, enrolments, terms, assessments,
grades, report cards and tuition fees (billed through 17 Ventes).

**Dépend de** : contacts, calendar, sales  
**Version** : 0.1.0

## Objets

| Classe | Champs |
|---|---|
| `SchoolYear` | name, start_date, end_date, is_current |
| `Level` | code, name, order, next_level |
| `Subject` | code, name |
| `SchoolClass` | year, level, name, capacity, main_teacher |
| `ClassSubject` | school_class, subject, coefficient, teacher |
| `Student` | contact, guardian, registration_number, birth_date, gender |
| `Enrollment` | student, school_class, date, state, decision |
| `Term` | year, name, order, start_date, end_date, closed |
| `Assessment` | class_subject, term, name, date, max_score, weight |
| `Grade` | assessment, enrollment, score, absent |
| `ReportCard` | enrollment, term, average, rank, class_size, details, appreciation, published |
| `FeeItem` | year, level, label, amount, due_date |
| `FeeInvoice` | enrollment, fee, invoice |
| `AttendanceEntry` | enrollment, date, status, hours |

## Règles de gestion

Module 42 École.

RG01 one active enrolment per student and school year; RG02 a class never exceeds its capacity;
RG03 a score lies between 0 and the assessment's max score, no grading in a closed term;
RG04 subject average = Σ(score/max × scale × weight)/Σweight over non-absent grades; general average =
Σ(subject avg × coefficient)/Σcoefficient; rank by general average (ties share the rank);
RG05 each fee item is billed once per enrolment to the guardian (else the student), via 17 Ventes;
RG06 end-of-year decision: average ≥ pass mark (P03) → promoted to the level's next level, else repeat.

## Services (interface publique)

- `register_student()`
- `enroll()`
- `transfer()`
- `record_grades()` — `scores` = {enrollment_id: score | None (absent)}.
- `subject_average()`
- `compute_report_cards()`
- `annual_average()`
- `decide_year_end()`
- `bill_fees()`
- `fees_balance()`

## Paramètres

- **P01** `numbering.student_pattern` (template, défaut `EL-{ENTITY}-{YYYY}-{SEQ:5}`)
- **P02** `grading.scale` (integer, défaut `20`)
- **P03** `grading.pass_mark` (decimal, défaut `10`)

## Droits

- `school.operate` : Exécuter les opérations métier du module (transitions, encaissements, clôtures)
- `school.view` : Consulter les données du module
- `school.manage` : Créer et modifier les fiches et référentiels du module

## Événements émis

- `school.enrolled`
- `school.report_cards_published`
- `school.fees_billed`

## API

CRUD sur `/api/v1/school/<objet>s` pour chaque classe (lecture `school.view`, écriture `school.manage` ; états, numéros et montants calculés non modifiables).

- `POST /api/v1/school/<Enrollment>/<id>/bill-fees` (`school.operate`)
- `POST /api/v1/school/<Enrollment>/<id>/transfer` (`school.operate`)
- `POST /api/v1/school/<Assessment>/<id>/grades` (`school.operate`)
- `POST /api/v1/school/<SchoolClass>/<id>/year-end` (`school.operate`)

## Tests

`modules/school/tests/test_services.py`
