from omni.vertical import T, Workflow

from . import services as s
from .models import OpticalOrder

M = "optician"
order_flow = Workflow(OpticalOrder, M, {
    "order": T(("draft",), "ordered", "change_opticalorder", "optician.order.ordered", "ordered_at"),
    "receive": T(("ordered",), "received", "change_opticalorder", "optician.order.received"),
    "deliver": T(("received",), "delivered", "deliver_opticalorder", "optician.order.delivered"),
    "cancel": T(("draft", "ordered"), "cancelled", "change_opticalorder", reason=True),
}, guards={"order": s.guard_order}, effects={"deliver": s.effect_deliver})
