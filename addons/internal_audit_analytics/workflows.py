from omni.vertical import T, Workflow

from . import services as s
from .models import Anomaly

M = "internal_audit_analytics"
anomaly_flow = Workflow(
    Anomaly,
    M,
    {
        "justify": T(("open",), "justified", "review_anomaly", "internal_audit_analytics.anomaly.justified"),
        "escalate": T(("open",), "escalated", "review_anomaly", "internal_audit_analytics.anomaly.escalated"),
    },
    guards={"justify": s.guard_justify, "escalate": s.guard_escalate},
)
