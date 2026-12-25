"""State machines of module 93 v0.2 (docs/05-etats.md)."""

from django.db.models.signals import post_save

from omni.vertical import T, Workflow, declare

from . import services as s
from .models import CashRemittance, Courier, CourierOrder, CourierPayout, Incident, MerchantPayout, Route, Stop

M = "courier"
declare(M, ["courier.cash.remitted", "courier.cash.over_limit"])  # emitted by actions and the daily task

courier_flow = Workflow(
    Courier,
    M,
    {
        "start_shift": T(("off",), "available", "change_courier"),
        "end_shift": T(("available",), "off", "change_courier"),
    },
    guards={"start_shift": s.guard_start_shift, "end_shift": s.guard_end_shift},
)
order_flow = Workflow(
    CourierOrder,
    M,
    {
        "assign": T(("created",), "assigned", "dispatch_order", "courier.order.assigned"),
        "pickup": T(("assigned",), "picked_up", "deliver_order", "courier.order.picked_up"),
        "deliver": T(("picked_up",), "delivered", "deliver_order", "courier.order.delivered"),
        "fail": T(("assigned", "picked_up"), "failed", "deliver_order", "courier.order.failed", reason=True),
        "cancel": T(("created", "assigned"), "cancelled", "dispatch_order", reason=True),
    },
    guards={
        "assign": s.guard_assign,
        "pickup": s.guard_pickup,
        "deliver": s.guard_deliver,
        "fail": s.guard_fail,
        "cancel": s.guard_cancel,
    },
)
route_flow = Workflow(
    Route,
    M,
    {
        "start": T(("planned",), "started", "dispatch_order", "courier.route.started"),
        "close": T(("started",), "closed", "dispatch_order"),
    },
    guards={"start": s.guard_start_route, "close": s.guard_close_route},
)
incident_flow = Workflow(
    Incident,
    M,
    {
        "resolve": T(("open",), "resolved", "deliver_order"),
    },
    guards={"resolve": s.guard_resolve_incident},
)
remittance_flow = Workflow(
    CashRemittance,
    M,
    {
        "validate": T(("open", "disputed"), "validated", "settle_courier", reason=True),
    },
    guards={"validate": s.guard_validate_remittance},
)
courier_payout_flow = Workflow(
    CourierPayout,
    M,
    {
        "pay": T(("draft",), "paid", "settle_courier", "courier.courier.paid"),
    },
    guards={"pay": s.guard_pay},
)
merchant_payout_flow = Workflow(
    MerchantPayout,
    M,
    {
        "pay": T(("draft",), "paid", "settle_courier", "courier.merchant.paid"),
    },
    guards={"pay": s.guard_pay},
)


def _stop_saved(sender, instance, **kw):
    s.reprice(instance)  # RG08 the distance and price follow the stops


post_save.connect(_stop_saved, sender=Stop, dispatch_uid="courier_stop_reprice")
post_save.connect(s.on_incident, sender=Incident, dispatch_uid="courier_incident_event")
post_save.connect(s.link_courier_payout, sender=CourierPayout, dispatch_uid="courier_payout_link")
post_save.connect(s.link_merchant_payout, sender=MerchantPayout, dispatch_uid="courier_merchant_payout_link")
