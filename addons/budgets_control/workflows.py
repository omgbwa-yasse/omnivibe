from omni.vertical import T, Workflow

from . import services as s
from .models import VarianceAlert

M = "budgets_control"
alert_flow = Workflow(
    VarianceAlert,
    M,
    {
        "explain": T(("open",), "explained", "explain_variancealert", "budgets_control.alert.explained"),
    },
    guards={"explain": s.guard_explain},
)
