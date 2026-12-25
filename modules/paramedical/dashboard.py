from django.db.models import F
from django.utils import timezone

from omni.vertical import Kpi, dashboard, live

from .models import ClientFile, Package, Session

M = "paramedical"
dashboard(
    M,
    Kpi("today", "Séances du jour", lambda e: live(Session, e, starts_at__date=timezone.localdate()).count()),
    Kpi("to_close", "Séances passées non clôturées",
        lambda e: live(Session, e, status="planned", starts_at__lt=timezone.now()).count(), tone="warn"),
    Kpi("open_files", "Dossiers ouverts", lambda e: live(ClientFile, e, closed_on__isnull=True).count()),
    Kpi("packages", "Forfaits en cours", lambda e: live(Package, e, used__lt=F("sessions")).count(), tone="good"),
)
