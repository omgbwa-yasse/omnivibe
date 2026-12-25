from omni.vertical import T, Workflow

from . import services as s
from .models import Resident

M = "nursing_home"
resident_flow = Workflow(Resident, M, {
    "hospitalise": T(("active",), "hospitalised", "change_resident", reason=True),
    "come_back": T(("hospitalised",), "active", "change_resident"),
    "leave": T(("active", "hospitalised"), "left", "change_resident", "nursing_home.resident.left", reason=True),
}, effects={"leave": s.effect_leave})
