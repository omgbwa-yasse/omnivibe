from omni.vertical import T, Workflow

from . import services as s
from .models import Assignment, Swap

M = "church_volunteers"

assignment_flow = Workflow(
    Assignment,
    M,
    {
        "confirm": T(("planned",), "confirmed", "change_assignment"),
        "decline": T(("planned", "confirmed"), "declined", "change_assignment", reason=True),
        "served": T(("planned", "confirmed"), "done", "change_assignment"),
        "absent": T(("planned", "confirmed"), "absent", "change_assignment"),
    },
)
swap_flow = Workflow(
    Swap, M,
    {"accept": T(("asked",), "accepted", "change_swap"), "refuse": T(("asked",), "refused", "change_swap")},
    effects={"accept": s.effect_accept_swap},
)
