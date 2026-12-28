from omni.vertical import Kpi, dashboard, live

from .models import Case

M = "church_discipline"

dashboard(
    M,
    Kpi("open", "Dossiers en cours", lambda e: live(Case, e).exclude(status="closed").count()),
    Kpi("restoring", "Restaurations en cours", lambda e: live(Case, e, status="restoring").count()),
)
