"""Business indicators of the module dashboard (/apps/pharmacy). Labels shown in French."""
from django.utils import timezone

from omni.vertical import Kpi, dashboard, live, total

from . import services as s
from .models import Dispensation, Prescription

M = "pharmacy"


def _today():
    return timezone.localdate()


dashboard(
    M,
    Kpi("today", "Délivrances du jour", lambda e: live(Dispensation, e, status="done", date=_today()).count()),
    Kpi("revenue_today", "Chiffre du jour",
        lambda e: total(live(Dispensation, e, status="done", date=_today()), "total"), "money",
        "Délivrances validées aujourd'hui", "good"),
    Kpi("partial", "Ordonnances partiellement servies", lambda e: live(Prescription, e, status="partial").count()),
    Kpi("expiring", "Lots bientôt périmés", lambda e: sum(1 for r in s.expiring(entity_id=e) if not r["expired"]),
        tone="warn"),
    Kpi("expired", "Lots périmés en stock", lambda e: sum(1 for r in s.expiring(entity_id=e) if r["expired"]),
        tone="warn"),
)
