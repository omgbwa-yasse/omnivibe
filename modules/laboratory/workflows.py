from omni.vertical import T, Workflow

from . import services as s
from .models import LabRequest

M = "laboratory"
request_flow = Workflow(LabRequest, M, {
    "collect": T(("requested",), "collected", "collect_labrequest", "laboratory.request.collected"),
    "analysed": T(("collected",), "analysed", "analyse_labrequest"),
    "validate": T(("analysed",), "validated", "validate_labrequest", "laboratory.request.validated"),
    "deliver": T(("validated",), "delivered", "deliver_labrequest", "laboratory.request.delivered"),
    "reopen": T(("validated",), "analysed", "validate_labrequest", reason=True),
    "cancel": T(("requested", "collected"), "cancelled", "change_labrequest", reason=True),
}, guards={"collect": s.guard_collect, "analysed": s.guard_analysed, "validate": s.guard_validate},
   effects={"deliver": s.effect_deliver})
