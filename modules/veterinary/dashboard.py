from django.utils import timezone

from omni.vertical import Kpi, dashboard, live

from .models import Vaccination, Visit

M = "veterinary"
dashboard(
    M,
    Kpi("today", "Consultations du jour", lambda e: live(Visit, e, date=timezone.localdate()).count()),
    Kpi("open", "Consultations en cours", lambda e: live(Visit, e, status="open").count()),
    Kpi("boosters", "Rappels de vaccin échus",
        lambda e: live(Vaccination, e, next_due__lte=timezone.localdate(), animal__deceased_on__isnull=True).count(),
        tone="warn"),
)
