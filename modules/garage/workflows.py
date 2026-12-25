"""Life cycles of module 49 (docs/05-etats.md): repair order, booking, warranty claim."""

from omni.vertical import T, Workflow, declare

from . import services as s
from .models import Booking, RepairOrder, WarrantyClaim

M = "garage"
declare(M, ["garage.quote.revised", "garage.service.due"])   # emitted by actions, not transitions
order_flow = Workflow(
    RepairOrder,
    M,
    {
        "quote": T(("draft",), "quoted", "change_repairorder", "garage.order.quoted"),
        "approve": T(("quoted",), "approved", "change_repairorder", "garage.order.approved", "approved_at"),
        "start": T(("draft", "quoted", "approved"), "in_progress", "work_repairorder", "garage.order.started"),
        "wait_parts": T(("in_progress",), "waiting_parts", "work_repairorder"),
        "resume": T(("waiting_parts",), "in_progress", "work_repairorder"),
        "finish": T(("in_progress",), "done", "work_repairorder", "garage.order.done"),
        "deliver": T(("done",), "delivered", "deliver_repairorder", "garage.order.delivered"),
        "cancel": T(
            ("draft", "quoted", "approved"), "cancelled", "change_repairorder", "garage.order.cancelled", reason=True
        ),
    },
    guards={
        "quote": s.guard_quote,
        "approve": s.guard_approve,
        "start": s.guard_start,
        "wait_parts": s.guard_wait,
        "resume": s.guard_resume,
        "finish": s.guard_finish,
        "deliver": s.guard_deliver,
    },
    effects={"finish": s.effect_done, "deliver": s.effect_deliver},
)

booking_flow = Workflow(
    Booking,
    M,
    {
        "arrive": T(("booked",), "arrived", "change_booking"),
        "no_show": T(("booked",), "no_show", "change_booking"),
        "cancel": T(("booked",), "cancelled", "change_booking", reason=True),
    },
    effects={"arrive": s.effect_arrive},
)

claim_flow = Workflow(
    WarrantyClaim,
    M,
    {
        "accept": T(("open",), "accepted", "decide_warrantyclaim", "garage.warranty.accepted"),
        "refuse": T(("open",), "refused", "decide_warrantyclaim", reason=True),
    },
    effects={"accept": s.effect_accept_claim},
)
