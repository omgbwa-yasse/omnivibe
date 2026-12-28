from omni.vertical import T, Workflow

from . import services as s
from .models import Bom, ManufacturingOrder

M = "manufacturing"

bom_flow = Workflow(
    Bom,
    M,
    {
        "activate": T(("draft",), "active", "manage_bom", "manufacturing.bom.activated"),
        "obsolete": T(("active",), "obsolete", "manage_bom", "manufacturing.bom.obsoleted"),
        "revise": T(("active",), "draft", "manage_bom"),
    },
    guards={"activate": s.guard_activate},
)
order_flow = Workflow(
    ManufacturingOrder,
    M,
    {
        "confirm": T(("draft",), "confirmed", "plan_manufacturingorder", "manufacturing.order.confirmed"),
        "finish": T(("confirmed", "in_progress"), "done", "produce_manufacturingorder", "manufacturing.order.done"),
        "cancel": T(
            ("draft", "confirmed", "in_progress"),
            "cancelled",
            "plan_manufacturingorder",
            "manufacturing.order.cancelled",
            reason=True,
        ),
    },
    guards={"confirm": s.guard_confirm, "finish": s.guard_finish, "cancel": s.guard_cancel},
)
