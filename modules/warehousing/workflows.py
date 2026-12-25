"""State machines of module 92 v0.2 (docs/05-etats.md)."""

from django.db.models.signals import post_save

from omni.vertical import T, Workflow, declare

from . import services as s
from .models import CycleCount, Discrepancy, Order, Parcel, PutawayTask, Receipt, StorageAgreement, Wave

M = "warehousing"
declare(M, ["warehousing.stock.expiring"])  # emitted by the daily task

agreement_flow = Workflow(
    StorageAgreement,
    M,
    {
        "activate": T(("draft",), "active", "manage_storageagreement"),
        "end": T(("active",), "ended", "manage_storageagreement", reason=True),
    },
)
receipt_flow = Workflow(
    Receipt,
    M,
    {
        "arrive": T(("expected",), "arrived", "receive_receipt", "warehousing.receipt.arrived"),
        "receive": T(("expected", "arrived"), "received", "receive_receipt", "warehousing.receipt.received"),
        "cancel": T(("expected",), "cancelled", "receive_receipt", reason=True),
    },
    guards={"arrive": s.guard_arrive, "receive": s.guard_receive},
)
putaway_flow = Workflow(
    PutawayTask,
    M,
    {
        "done": T(("open",), "done", "move_stockunit"),
    },
    guards={"done": s.guard_putaway},
)
discrepancy_flow = Workflow(
    Discrepancy,
    M,
    {
        "notify": T(("open",), "notified", "receive_receipt", "warehousing.discrepancy.notified"),
        "close": T(("open", "notified"), "closed", "receive_receipt", reason=True),
    },
    guards={"notify": s.guard_notify_discrepancy},
)
order_flow = Workflow(
    Order,
    M,
    {
        "allocate": T(("open",), "allocated", "pick_order"),
        "pick": T(("open", "allocated"), "picked", "pick_order", "warehousing.order.picked"),
        "ship": T(("picked",), "shipped", "pick_order", "warehousing.order.shipped"),
        "cancel": T(("open", "allocated"), "cancelled", "pick_order", reason=True),
    },
    guards={"allocate": s.guard_allocate, "pick": s.guard_pick, "ship": s.guard_ship, "cancel": s.guard_cancel_order},
    effects={"ship": s.effect_ship},
)
wave_flow = Workflow(
    Wave,
    M,
    {
        "release": T(("open",), "released", "pick_order", "warehousing.wave.released"),
        "close": T(("released",), "closed", "pick_order"),
    },
    guards={"release": s.guard_release_wave, "close": s.guard_close_wave},
)
count_flow = Workflow(
    CycleCount,
    M,
    {
        "start": T(("planned",), "counting", "count_stock"),
        "validate": T(("counting",), "validated", "validate_count", "warehousing.count.validated"),
        "cancel": T(("planned", "counting"), "cancelled", "count_stock", reason=True),
    },
    guards={"start": s.guard_start_count, "validate": s.guard_validate_count},
)

post_save.connect(s.label_parcel, sender=Parcel, dispatch_uid="wms_parcel_sscc")
