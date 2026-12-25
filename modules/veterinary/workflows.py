from omni.vertical import T, Workflow

from . import services as s
from .models import Visit

M = "veterinary"
visit_flow = Workflow(Visit, M, {
    "close": T(("open",), "closed", "treat_visit", "veterinary.visit.closed"),
    "cancel": T(("open",), "cancelled", "change_visit", reason=True),
}, guards={"close": s.guard_close}, effects={"close": s.effect_close})
