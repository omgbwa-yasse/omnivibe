from omni.vertical import VResource, side_menu

from . import services as s
from .models import AnalyticRun, AnalyticTest, Anomaly
from .workflows import anomaly_flow

M = "internal_audit_analytics"
tests = VResource(
    model=AnalyticTest,
    endpoint=f"{M}/tests",
    module=M,
    label="Tests analytiques",
    fields=["id", "entity_id", "code", "name", "kind", "threshold", "days", "count", "severity", "order", "is_active"],
    writable=["code", "name", "kind", "threshold", "days", "count", "severity", "order", "is_active"],
    filters={"kind"},
    ordering="order",
)
runs = VResource(
    model=AnalyticRun,
    endpoint=f"{M}/runs",
    module=M,
    label="Analyses des écritures",
    group="Contrôles",
    fields=["id", "entity_id", "start", "end", "entries", "anomalies", "ran_at", "summary"],
    writable=["start", "end"],
    filters=set(),
    ordering="-id",
    actions={"run": s.execute},
)
anomalies = VResource(
    model=Anomaly,
    endpoint=f"{M}/anomalies",
    module=M,
    label="Anomalies",
    group="Contrôles",
    workflow=anomaly_flow,
    fields=[
        "id",
        "entity_id",
        "run_id",
        "test_id",
        "entry_number",
        "date",
        "account",
        "partner",
        "amount",
        "description",
        "justification",
        "finding_ref",
        "status",
    ],
    writable=["justification"],
    filters={"test_id", "account"},
    ordering="-amount",
)
urlpatterns = [*tests.urls(), *runs.urls(), *anomalies.urls()]

from . import dashboard  # noqa: E402,F401

side_menu(M, "anomalies", "runs", counts={"anomalies": "status=open"})
