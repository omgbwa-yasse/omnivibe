from omni.vertical import T, Workflow

from . import services as s
from .models import MissionApplication

application_flow = Workflow(
    MissionApplication,
    "associations_volunteers",
    {
        "accept": T(("pending", "declined"), "accepted", "change_missionapplication"),
        "decline": T(("pending", "accepted"), "declined", "change_missionapplication", reason=True),
    },
    guards={"accept": s.guard_accept},
)
