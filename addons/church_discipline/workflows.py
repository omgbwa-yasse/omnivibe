from omni.vertical import T, Workflow

from . import services as s
from .models import Case

M = "church_discipline"

case_flow = Workflow(
    Case,
    M,
    {
        "hear": T(("open",), "hearing", "handle_case"),
        "decide": T(("hearing", "appealed"), "decided", "decide_case", "church_discipline.case.decided"),
        "appeal": T(("decided",), "appealed", "handle_case", reason=True),
        "restore": T(("decided",), "restoring", "handle_case"),
        "close": T(("open", "decided", "restoring"), "closed", "decide_case", reason=True),
    },
    guards={"decide": s.guard_decide, "appeal": s.guard_appeal, "close": s.guard_close},
)
