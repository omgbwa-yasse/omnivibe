from omni.vertical import Kpi, dashboard, live

from .models import Assignment, Qualification, Swap

M = "church_volunteers"

dashboard(
    M,
    Kpi("volunteers", "Bénévoles qualifiés", lambda e: live(Qualification, e).values("member").distinct().count()),
    Kpi("to_confirm", "Tours à confirmer", lambda e: live(Assignment, e, status="planned").count(), tone="warn"),
    Kpi("swaps", "Échanges demandés", lambda e: live(Swap, e, status="asked").count()),
)
