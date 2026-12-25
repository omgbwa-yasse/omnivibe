"""Indicators of the university dashboard (/apps/university)."""
from django.db.models import Avg
from django.utils import timezone

from omni.vertical import Kpi, dashboard

from .models import AcademicRegistration, Diploma, ExamSession, Program

dashboard(
    "university",
    Kpi("students", "Étudiants inscrits", lambda e: AcademicRegistration.objects.filter(
        entity_id=e, state="active").count()),
    Kpi("programs", "Formations", lambda e: Program.objects.filter(entity_id=e).count()),
    Kpi("to_deliberate", "Sessions d'examen à délibérer", lambda e: ExamSession.objects.filter(
        entity_id=e, deliberated=False).count(), tone="warn"),
    Kpi("diplomas", "Diplômes délivrés cette année", lambda e: Diploma.objects.filter(
        entity_id=e, awarded_on__year=timezone.localdate().year).count()),
    Kpi("average", "Moyenne des diplômés", lambda e: round(
        Diploma.objects.filter(entity_id=e).aggregate(a=Avg("average"))["a"] or 0, 2), hint="Sur 20"),
)
