"""R — indicators of /apps/church."""

from django.db.models import Sum
from django.utils import timezone

from omni.vertical import Kpi, dashboard, live, total

from .models import Appointment, Contribution, Enrollment, Member, PrayerRequest, Service

M = "church"


def _month(e):
    return live(Contribution, e, status="recorded", date__gte=timezone.localdate().replace(day=1))


def _last_service(e):
    s = live(Service, e).order_by("-date").first()
    return s.headcount if s else 0


dashboard(
    M,
    Kpi("members", "Membres", lambda e: live(Member, e, status="member").count()),
    Kpi("visitors", "Visiteurs à suivre", lambda e: live(Member, e, status="visitor").count(), tone="warn"),
    Kpi("attendance", "Présents au dernier culte", _last_service),
    Kpi("tithes", "Dîmes du mois", lambda e: total(_month(e).filter(fund__is_tithe=True), "amount"), "money"),
    Kpi("gifts", "Dons du mois", lambda e: _month(e).aggregate(s=Sum("amount"))["s"] or 0, "money"),
    Kpi("integration", "Nouveaux en parcours d'intégration", lambda e: live(Enrollment, e, status="running").count()),
    Kpi("appointments", "Rendez-vous pastoraux à venir",
        lambda e: live(Appointment, e, status="booked", starts_at__gte=timezone.now()).count()),
    Kpi("prayers", "Sujets de prière ouverts", lambda e: live(PrayerRequest, e, status="open").count()),
)
