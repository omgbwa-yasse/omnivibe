from django.utils import timezone

from omni.vertical import Kpi, dashboard, live

from .models import OpticalOrder

M = "optician"
dashboard(
    M,
    Kpi("quotes", "Devis en cours", lambda e: live(OpticalOrder, e, status="draft").count()),
    Kpi("at_lab", "Au laboratoire", lambda e: live(OpticalOrder, e, status="ordered").count()),
    Kpi("late", "Retards du laboratoire",
        lambda e: live(OpticalOrder, e, status="ordered", promised_on__lt=timezone.localdate()).count(), tone="warn"),
    Kpi("to_fit", "Équipements à remettre", lambda e: live(OpticalOrder, e, status="received").count(), tone="good"),
)
