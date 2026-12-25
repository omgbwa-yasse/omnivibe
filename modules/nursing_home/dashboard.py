from django.db.models import Sum
from django.utils import timezone

from omni.vertical import Kpi, dashboard, live

from . import services as s
from .models import CarePlanItem, Resident, Room

M = "nursing_home"


def _free(e):
    cap = live(Room, e).aggregate(n=Sum("capacity"))["n"] or 0
    return cap - live(Resident, e).exclude(status="left").count()


dashboard(
    M,
    Kpi("residents", "Résidents présents", lambda e: live(Resident, e, status="active").count()),
    Kpi("hospital", "Résidents hospitalisés", lambda e: live(Resident, e, status="hospitalised").count()),
    Kpi("free", "Places libres", _free, tone="good"),
    Kpi("doses", "Prises du jour non tracées", lambda e: len(s.doses_due(entity_id=e)), tone="warn"),
    Kpi("reviews", "Plans de soins à réévaluer",
        lambda e: live(CarePlanItem, e, is_active=True, review_on__lte=timezone.localdate()).count(), tone="warn"),
)
