from omni.vertical import Kpi, dashboard, live

from .models import VarianceAlert

M = "budgets_control"

dashboard(
    M,
    Kpi("open", "Écarts à expliquer", lambda e: live(VarianceAlert, e, status="open").count(), tone="warn"),
    Kpi(
        "critical",
        "Dépassements critiques",
        lambda e: live(VarianceAlert, e, status="open", level__tone="danger").count(),
        tone="warn",
    ),
)
