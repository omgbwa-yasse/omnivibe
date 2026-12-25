from omni.vertical import T, Workflow

from . import services as s
from .models import TreatmentPlan

M = "dental"
plan_flow = Workflow(TreatmentPlan, M, {
    "accept": T(("draft",), "accepted", "change_treatmentplan", "dental.plan.accepted", "accepted_at"),
    "finish": T(("accepted",), "done", "treat_treatmentplan", "dental.plan.done"),
    "cancel": T(("draft", "accepted"), "cancelled", "change_treatmentplan", reason=True),
}, guards={"accept": s.guard_accept, "finish": s.guard_finish}, effects={"finish": s.effect_finish})
