from omni.vertical import T, Workflow

from . import services as s
from .models import Session

M = "church_sunday_school"

session_flow = Workflow(Session, M, {"close": T(("open",), "closed", "change_session")},
                        guards={"close": s.guard_close})
