from omni.vertical import T, Workflow

from . import services as s
from .models import Session

M = "paramedical"
session_flow = Workflow(Session, M, {
    "done": T(("planned",), "done", "treat_session", "paramedical.session.done"),
    "no_show": T(("planned",), "no_show", "treat_session", "paramedical.session.no_show"),
    "cancel": T(("planned",), "cancelled", "change_session", reason=True),
}, guards={"cancel": s.guard_cancel}, effects={"done": s.effect_done, "no_show": s.effect_no_show})
