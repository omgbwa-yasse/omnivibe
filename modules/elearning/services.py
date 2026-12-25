"""Module 43 E-learning.

RG01 enrolment only in a published course, once per learner; RG02 progress = lessons done / lessons;
RG03 a quiz question scores its points only if the chosen answers equal exactly the correct ones;
RG04 attempts are limited by the quiz; RG05 a late submission is refused unless the assignment accepts it
(then flagged late); RG06 a grade lies between 0 and the assignment max score; RG07 a course is completed
when every lesson is done and every quiz's best attempt reaches the course pass mark.
"""
from __future__ import annotations

from django.db import transaction
from django.utils import timezone

from omni.sector import ZERO, D, RuleError, emit

from .models import Assignment, Course, CourseEnrollment, Lesson, LessonProgress, Quiz, QuizAttempt, Submission


@transaction.atomic
def enroll(*, course: Course, learner, actor=None) -> CourseEnrollment:
    if course.state != "published":
        raise RuleError("RG01", "Le cours n'est pas publié.")
    if CourseEnrollment.objects.filter(course=course, learner=learner).exists():
        raise RuleError("RG01", "Déjà inscrit à ce cours.")
    e = CourseEnrollment.objects.create(entity=course.entity, course=course, learner=learner,
                                        enrolled_at=timezone.now(), created_by=actor)
    emit("elearning.enrolled", e)
    return e


def publish(course: Course, *, actor=None) -> Course:
    if not course.lessons.exists():
        raise RuleError("RG01", "Un cours sans leçon ne peut pas être publié.")
    course.state = "published"
    course.save(update_fields=["state", "updated_at"])
    return course


def _refresh(e: CourseEnrollment) -> CourseEnrollment:
    total = e.course.lessons.count()
    done = e.lessons_done.count()
    e.progress = int(done * 100 / total) if total else 0
    quizzes_ok = all(best_percent(e, q) >= e.course.pass_percent for q in e.course.quizzes.all())
    if e.progress == 100 and quizzes_ok and not e.completed_at:
        e.completed_at = timezone.now()
        emit("elearning.course_completed", e)
    e.save(update_fields=["progress", "completed_at", "updated_at"])
    return e


@transaction.atomic
def complete_lesson(e: CourseEnrollment, *, lesson_id: int, actor=None) -> CourseEnrollment:
    lesson = Lesson.objects.get(pk=lesson_id, course=e.course)
    LessonProgress.objects.get_or_create(enrollment=e, lesson=lesson,
                                         defaults={"entity": e.entity, "completed_at": timezone.now()})
    return _refresh(e)


def best_percent(e: CourseEnrollment, quiz: Quiz) -> int:
    return max((a.percent for a in e.attempts.filter(quiz=quiz)), default=0)


@transaction.atomic
def submit_quiz(e: CourseEnrollment, *, quiz_id: int, answers: dict, actor=None) -> QuizAttempt:
    """`answers` = {question_id: [choice_id, ...]}."""
    quiz = Quiz.objects.get(pk=quiz_id, course=e.course)
    if e.attempts.filter(quiz=quiz).count() >= quiz.max_attempts:
        raise RuleError("RG04", "Nombre maximal de tentatives atteint.")
    score = maximum = ZERO
    for q in quiz.questions.prefetch_related("choices"):
        maximum += q.points
        correct = {c.pk for c in q.choices.all() if c.is_correct}
        given = {int(x) for x in answers.get(str(q.pk), answers.get(q.pk, []))}
        if given == correct:
            score += q.points
    attempt = QuizAttempt.objects.create(entity=e.entity, enrollment=e, quiz=quiz, answers=answers, score=score,
                                         max_score=maximum, submitted_at=timezone.now(),
                                         percent=int(score * 100 / maximum) if maximum else 0)
    _refresh(e)
    return attempt


@transaction.atomic
def submit_assignment(e: CourseEnrollment, *, assignment_id: int, content: str = "", url: str = "",
                      actor=None) -> Submission:
    a = Assignment.objects.get(pk=assignment_id, course=e.course)
    now = timezone.now()
    late = now > a.due_at
    if late and not a.accept_late:
        raise RuleError("RG05", "La date limite est dépassée.")
    return Submission.objects.create(entity=e.entity, assignment=a, enrollment=e, content=content, url=url,
                                     submitted_at=now, late=late)


@transaction.atomic
def grade_submission(sub: Submission, *, score, feedback: str = "", actor=None) -> Submission:
    if not (ZERO <= D(score) <= sub.assignment.max_score):
        raise RuleError("RG06", "Note hors barème.", "score")
    sub.score, sub.feedback = D(score), feedback
    sub.save(update_fields=["score", "feedback", "updated_at"])
    emit("elearning.submission_graded", sub)
    return sub


def course_report(course: Course) -> dict:
    ens = list(course.enrollments.all())
    return {"learners": len(ens), "completed": sum(1 for e in ens if e.completed_at),
            "average_progress": round(sum(e.progress for e in ens) / len(ens)) if ens else 0}
