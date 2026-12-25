"""Indicators of the school dashboard (/apps/school)."""
from django.db.models import Avg
from django.utils import timezone

from omni.vertical import Kpi, dashboard, ratio

from .models import AttendanceEntry, Enrollment, ReportCard, SchoolClass, SchoolYear


def _year(e):
    return SchoolYear.objects.filter(entity_id=e, is_current=True).first()


def _active(e):
    return Enrollment.objects.filter(entity_id=e, state=Enrollment.State.ACTIVE)


def _absences_month(e):
    t = timezone.localdate()
    return AttendanceEntry.objects.filter(entity_id=e, date__year=t.year, date__month=t.month, status="absent").count()


dashboard(
    "school",
    Kpi("students", "Élèves inscrits", lambda e: _active(e).count(), hint="Inscriptions en cours"),
    Kpi("classes", "Classes", lambda e: SchoolClass.objects.filter(entity_id=e).count()),
    Kpi("avg_class", "Élèves par classe", lambda e: round(
        _active(e).count() / max(SchoolClass.objects.filter(entity_id=e).count(), 1), 1)),
    Kpi("absences", "Absences du mois", _absences_month, tone="warn"),
    Kpi("average", "Moyenne générale des bulletins", lambda e: round(
        ReportCard.objects.filter(entity_id=e).aggregate(a=Avg("average"))["a"] or 0, 2), hint="Sur 20"),
    Kpi("promoted", "Taux de passage", lambda e: ratio(
        _active(e).filter(decision="promoted").count(), _active(e).exclude(decision="").count()), kind="percent",
        hint="Parmi les décisions de fin d'année prises"),
)
