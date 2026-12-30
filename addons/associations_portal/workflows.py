from omni.vertical import T, Workflow

from . import services as s
from .models import DuesPledge

pledge_flow = Workflow(
    DuesPledge,
    "associations_portal",
    {
        "accept": T(("pending",), "accepted", "change_duespledge"),
        "decline": T(("pending",), "declined", "change_duespledge", reason=True),
    },
    guards={"accept": s.guard_accept_pledge},
)
