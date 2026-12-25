# 43 — E-learning (`elearning`)

Module 43 E-learning: courses, modules and lessons, quizzes with auto-correction, assignments, progress.

**Dépend de** : contacts  
**Version** : 0.1.0

## Objets

| Classe | Champs |
|---|---|
| `Course` | code, title, description, instructor, state, pass_percent |
| `Lesson` | course, title, order, kind, content, url, duration_minutes |
| `Quiz` | course, title, max_attempts, time_limit_minutes |
| `Question` | quiz, text, points, multiple, order |
| `Choice` | question, text, is_correct |
| `Assignment` | course, title, instructions, due_at, max_score, accept_late |
| `CourseEnrollment` | course, learner, enrolled_at, progress, completed_at |
| `LessonProgress` | enrollment, lesson, completed_at |
| `QuizAttempt` | enrollment, quiz, answers, score, max_score, percent, submitted_at |
| `Submission` | assignment, enrollment, content, url, submitted_at, late, score, feedback |

## Règles de gestion

Module 43 E-learning.

RG01 enrolment only in a published course, once per learner; RG02 progress = lessons done / lessons;
RG03 a quiz question scores its points only if the chosen answers equal exactly the correct ones;
RG04 attempts are limited by the quiz; RG05 a late submission is refused unless the assignment accepts it
(then flagged late); RG06 a grade lies between 0 and the assignment max score; RG07 a course is completed
when every lesson is done and every quiz's best attempt reaches the course pass mark.

## Services (interface publique)

- `enroll()`
- `publish()`
- `complete_lesson()`
- `best_percent()`
- `submit_quiz()` — `answers` = {question_id: [choice_id, ...]}.
- `submit_assignment()`
- `grade_submission()`
- `course_report()`

## Paramètres

Aucun.

## Droits

- `elearning.operate` : Exécuter les opérations métier du module (transitions, encaissements, clôtures)
- `elearning.view` : Consulter les données du module
- `elearning.manage` : Créer et modifier les fiches et référentiels du module

## Événements émis

- `elearning.enrolled`
- `elearning.course_completed`
- `elearning.submission_graded`

## API

CRUD sur `/api/v1/elearning/<objet>s` pour chaque classe (lecture `elearning.view`, écriture `elearning.manage` ; états, numéros et montants calculés non modifiables).

- `POST /api/v1/elearning/<Course>/<id>/publish` (`elearning.operate`)
- `POST /api/v1/elearning/<Course>/<id>/report` (`elearning.operate`)
- `POST /api/v1/elearning/<CourseEnrollment>/<id>/complete-lesson` (`elearning.operate`)
- `POST /api/v1/elearning/<CourseEnrollment>/<id>/submit-quiz` (`elearning.operate`)
- `POST /api/v1/elearning/<CourseEnrollment>/<id>/submit-assignment` (`elearning.operate`)
- `POST /api/v1/elearning/<Submission>/<id>/grade` (`elearning.operate`)

## Tests

`modules/elearning/tests/test_services.py`
