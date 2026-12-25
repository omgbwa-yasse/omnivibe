from omni.vertical import T, Workflow

from . import services as s
from .models import CropCycle

M = "farming"
cycle_flow = Workflow(CropCycle, M, {
    "sow": T(("planned",), "growing", "change_cropcycle", "farming.cycle.sown"),
    "close_harvest": T(("growing",), "harvested", "harvest_cropcycle", "farming.cycle.harvested", stamp=False),
    "fail": T(("planned", "growing"), "failed", "change_cropcycle", reason=True),
}, guards={"sow": s.guard_sow})
