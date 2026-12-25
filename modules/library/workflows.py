from omni.vertical import T, Workflow, declare

from . import services as s
from .models import Hold, Item

M = "library"
declare(M, ["library.item.checked_out", "library.hold.ready"])
item_flow = Workflow(Item, M, {
    "repair": T(("available",), "repair", "change_item", reason=True),
    "back_on_shelf": T(("repair", "lost"), "available", "change_item"),
    "withdraw": T(("available", "repair", "lost"), "withdrawn", "weed_item", "library.item.withdrawn", reason=True),
})
hold_flow = Workflow(Hold, M, {
    "cancel": T(("waiting", "ready"), "cancelled", "change_hold", reason=True),
})
