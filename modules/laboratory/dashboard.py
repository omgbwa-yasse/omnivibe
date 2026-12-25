"""Business indicators of the module dashboard (/apps/laboratory). Labels shown in French."""
from django.utils import timezone

from omni.vertical import Kpi, dashboard, live

from .models import LabRequest, LabResult

M = "laboratory"

dashboard(
    M,
    Kpi("to_collect", "Prélèvements à faire", lambda e: live(LabRequest, e, status="requested").count()),
    Kpi("in_lab", "En cours d'analyse", lambda e: live(LabRequest, e, status__in=("collected", "analysed")).count()),
    Kpi("to_validate", "À valider", lambda e: live(LabRequest, e, status="analysed").count(), tone="warn"),
    Kpi("late", "Résultats en retard",
        lambda e: live(LabRequest, e, status__in=("collected", "analysed"), due_at__lt=timezone.now()).count(),
        tone="warn"),
    Kpi("critical", "Valeurs critiques non validées",
        lambda e: live(LabResult, e, flag="C", request__status__in=("collected", "analysed")).count(), tone="warn"),
    Kpi("delivered_today", "Comptes rendus remis aujourd'hui",
        lambda e: live(LabRequest, e, status="delivered", updated_at__date=timezone.localdate()).count(),
        tone="good"),
)
