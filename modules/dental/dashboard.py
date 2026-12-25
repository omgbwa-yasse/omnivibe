from django.utils import timezone

from omni.vertical import Kpi, dashboard, live, total

from .models import DentalPatient, TreatmentPlan

M = "dental"
dashboard(
    M,
    Kpi("quotes", "Devis en attente d'accord", lambda e: live(TreatmentPlan, e, status="draft").count()),
    Kpi("in_care", "Traitements en cours", lambda e: live(TreatmentPlan, e, status="accepted").count()),
    Kpi("recalls", "Contrôles à rappeler",
        lambda e: live(DentalPatient, e, next_recall__lte=timezone.localdate()).count(), tone="warn"),
    Kpi("accepted_value", "Devis acceptés à réaliser",
        lambda e: total(live(TreatmentPlan, e, status="accepted"), "total"), "money"),
)
