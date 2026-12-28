from omni.vertical import Kpi, dashboard, live

from .models import Anomaly

M = "internal_audit_analytics"
dashboard(
    M,
    Kpi("open", "Anomalies à examiner", lambda e: live(Anomaly, e, status="open").count(), tone="warn"),
    Kpi("findings", "Constats levés", lambda e: live(Anomaly, e, status="escalated").count()),
)
