"""R — indicators of /apps/associations."""

from django.db.models import Sum
from django.utils import timezone

from omni.vertical import Kpi, dashboard, live

from .models import DuesCall, DuesLine, Meeting, Member, SolidarityRequest

M = "associations"


def _late(e):
    return live(DuesLine, e, status="open", due_date__lt=timezone.localdate()).values("member").distinct().count()


def _rate(e):
    expected = live(DuesCall, e).exclude(status="draft").aggregate(s=Sum("expected"))["s"] or 0
    collected = live(DuesCall, e).exclude(status="draft").aggregate(s=Sum("collected"))["s"] or 0
    return round(collected * 100 / expected) if expected else 0


dashboard(
    M,
    Kpi("members", "Adhérents actifs", lambda e: live(Member, e, status="active").count()),
    Kpi("applicants", "Adhésions à valider", lambda e: live(Member, e, status="applicant").count(), tone="warn"),
    Kpi("late", "Adhérents en retard de cotisation", _late, tone="warn"),
    Kpi("rate", "Taux de recouvrement (%)", _rate),
    Kpi("meetings", "Réunions à venir",
        lambda e: live(Meeting, e, status__in=("planned", "convened"), starts_at__gte=timezone.now()).count()),
    Kpi("aids", "Demandes de solidarité à traiter", lambda e: live(SolidarityRequest, e, status="submitted").count()),
)
