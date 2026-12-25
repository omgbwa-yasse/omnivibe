"""Indicators of the e-learning dashboard (/apps/elearning)."""
from django.db.models import Avg

from omni.vertical import Kpi, dashboard, ratio

from .models import Course, CourseEnrollment, QuizAttempt, Submission

dashboard(
    "elearning",
    Kpi("courses", "Cours publiés", lambda e: Course.objects.filter(entity_id=e, state="published").count()),
    Kpi("learners", "Apprenants inscrits", lambda e: CourseEnrollment.objects.filter(entity_id=e).count()),
    Kpi("completion", "Taux d'achèvement", lambda e: ratio(
        CourseEnrollment.objects.filter(entity_id=e, completed_at__isnull=False).count(),
        CourseEnrollment.objects.filter(entity_id=e).count()), kind="percent"),
    Kpi("progress", "Progression moyenne", lambda e: round(
        CourseEnrollment.objects.filter(entity_id=e).aggregate(a=Avg("progress"))["a"] or 0, 1), kind="percent"),
    Kpi("quiz", "Score moyen aux quiz", lambda e: round(
        QuizAttempt.objects.filter(entity_id=e).aggregate(a=Avg("percent"))["a"] or 0, 1), kind="percent"),
    Kpi("to_grade", "Devoirs à corriger", lambda e: Submission.objects.filter(entity_id=e, score__isnull=True).count(),
        tone="warn"),
)
