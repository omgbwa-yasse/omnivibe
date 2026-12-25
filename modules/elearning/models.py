"""Module 43 E-learning: courses, modules and lessons, quizzes with auto-correction, assignments, progress."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Course(SectorModel):
    code = models.SlugField(_("code"), max_length=30)
    title = models.CharField(_("title"), max_length=200)
    description = models.TextField(_("description"), blank=True)
    instructor = models.ForeignKey("omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT,
                                   related_name="+")
    state = models.CharField(_("state"), max_length=10, default="draft",
                             choices=[("draft", _("Draft")), ("published", _("Published")),
                                      ("archived", _("Archived"))])
    pass_percent = models.PositiveIntegerField(_("pass mark %"), default=50)


class Lesson(SectorModel):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="lessons")
    title = models.CharField(_("title"), max_length=200)
    order = models.PositiveIntegerField(_("order"), default=0)
    kind = models.CharField(_("kind"), max_length=10, default="text",
                            choices=[("text", _("Text")), ("video", _("Video")), ("file", _("File")),
                                     ("link", _("Link"))])
    content = models.TextField(_("content"), blank=True)
    url = models.URLField(_("URL"), blank=True)
    duration_minutes = models.PositiveIntegerField(_("duration"), default=0)

    class Meta:
        ordering = ["order", "id"]


class Quiz(SectorModel):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="quizzes")
    title = models.CharField(_("title"), max_length=200)
    max_attempts = models.PositiveIntegerField(_("max attempts"), default=3)
    time_limit_minutes = models.PositiveIntegerField(_("time limit"), null=True, blank=True)


class Question(SectorModel):
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="questions")
    text = models.TextField(_("question"))
    points = models.DecimalField(_("points"), max_digits=5, decimal_places=2, default=1)
    multiple = models.BooleanField(_("several correct answers"), default=False)
    order = models.PositiveIntegerField(default=0)


class Choice(SectorModel):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="choices")
    text = models.CharField(_("answer"), max_length=255)
    is_correct = models.BooleanField(_("correct"), default=False)


class Assignment(SectorModel):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="assignments")
    title = models.CharField(_("title"), max_length=200)
    instructions = models.TextField(_("instructions"), blank=True)
    due_at = models.DateTimeField(_("due"))
    max_score = models.DecimalField(_("max score"), max_digits=5, decimal_places=2, default=20)
    accept_late = models.BooleanField(_("accept late work"), default=True)


class CourseEnrollment(SectorModel):
    course = models.ForeignKey(Course, on_delete=models.PROTECT, related_name="enrollments")
    learner = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    enrolled_at = models.DateTimeField(_("enrolled at"))
    progress = models.PositiveIntegerField(_("progress %"), default=0)
    completed_at = models.DateTimeField(_("completed at"), null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["course", "learner"], name="elearning_enroll_uniq")]


class LessonProgress(SectorModel):
    enrollment = models.ForeignKey(CourseEnrollment, on_delete=models.CASCADE, related_name="lessons_done")
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name="+")
    completed_at = models.DateTimeField(_("completed at"))

    class Meta:
        constraints = [models.UniqueConstraint(fields=["enrollment", "lesson"], name="elearning_lesson_once")]


class QuizAttempt(SectorModel):
    enrollment = models.ForeignKey(CourseEnrollment, on_delete=models.CASCADE, related_name="attempts")
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="attempts")
    answers = models.JSONField(_("answers"), default=dict)
    score = models.DecimalField(_("score"), max_digits=6, decimal_places=2, default=0)
    max_score = models.DecimalField(_("max score"), max_digits=6, decimal_places=2, default=0)
    percent = models.PositiveIntegerField(_("percent"), default=0)
    submitted_at = models.DateTimeField(_("submitted at"))


class Submission(SectorModel):
    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE, related_name="submissions")
    enrollment = models.ForeignKey(CourseEnrollment, on_delete=models.CASCADE, related_name="submissions")
    content = models.TextField(_("answer"), blank=True)
    url = models.URLField(_("file or link"), blank=True)
    submitted_at = models.DateTimeField(_("submitted at"))
    late = models.BooleanField(_("late"), default=False)
    score = models.DecimalField(_("score"), max_digits=5, decimal_places=2, null=True, blank=True)
    feedback = models.TextField(_("feedback"), blank=True)
