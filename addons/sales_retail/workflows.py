from omni.vertical import T, Workflow

from . import services as s
from .models import Preorder, SupplierReturn

M = "sales_retail"
preorder_flow = Workflow(
    Preorder,
    M,
    {
        "arrive": T(("open",), "arrived", "change_preorder", "sales_retail.preorder.arrived"),
        "deliver": T(("open", "arrived"), "delivered", "deliver_preorder", "sales_retail.preorder.delivered"),
        "cancel": T(("open", "arrived"), "cancelled", "change_preorder", reason=True),
    },
    effects={"deliver": s.effect_deliver},
)
return_flow = Workflow(
    SupplierReturn,
    M,
    {
        "send": T(("draft",), "sent", "send_supplierreturn", "sales_retail.return.sent"),
        "credit": T(("sent",), "credited", "send_supplierreturn", "sales_retail.return.credited"),
        "cancel": T(("draft",), "cancelled", "change_supplierreturn", reason=True),
    },
    guards={"send": s.guard_send, "credit": s.guard_credit},
)
