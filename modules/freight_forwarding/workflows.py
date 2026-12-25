"""State machines of module 65 v0.2 (docs/05-etats.md)."""

from django.db.models.signals import post_save

from omni.vertical import T, Workflow, declare

from . import services as s
from .models import CargoClaim, Declaration, Haulage, Package, Quotation, Shipment, Subcontract

M = "freight_forwarding"
declare(M, ["freight_forwarding.container.free_time_ending"])  # emitted by the daily task

shipment_flow = Workflow(
    Shipment,
    M,
    {
        "documents": T(("opened",), "documents", "change_shipment"),
        "declare": T(("documents",), "declared", "change_shipment", "freight_forwarding.shipment.declared"),
        "release": T(("declared",), "released", "release_shipment", "freight_forwarding.shipment.released"),
        "deliver": T(("released",), "delivered", "change_shipment", "freight_forwarding.shipment.delivered"),
        "close": T(("delivered",), "closed", "invoice_shipment", "freight_forwarding.shipment.closed"),
        "cancel": T(("opened", "documents"), "cancelled", "change_shipment", reason=True),
    },
    guards={
        "documents": s.guard_documents,
        "declare": s.guard_declare,
        "release": s.guard_release,
        "close": s.guard_close,
    },
    effects={
        "documents": s.effect_track("documents_received"),
        "declare": s.effect_track("declared"),
        "release": s.effect_track("released"),
        "deliver": s.effect_track("delivered"),
    },
)

declaration_flow = Workflow(
    Declaration,
    M,
    {
        "lodge": T(("draft",), "lodged", "change_declaration"),
        "assess": T(("lodged",), "assessed", "change_declaration"),
        "pay": T(("assessed",), "paid", "pay_declaration", "freight_forwarding.duties.paid"),
    },
    guards={"lodge": s.guard_lodge, "pay": s.guard_pay},
    effects={"pay": s.effect_pay},
)

quotation_flow = Workflow(
    Quotation,
    M,
    {
        "send": T(("draft",), "sent", "change_quotation", "freight_forwarding.quotation.sent"),
        "accept": T(("sent",), "accepted", "change_quotation", "freight_forwarding.quotation.accepted"),
        "refuse": T(("sent",), "refused", "change_quotation", reason=True),
    },
    guards={"send": s.guard_send_quote, "accept": s.guard_accept_quote},
    effects={"accept": s.effect_accept_quote},
)

haulage_flow = Workflow(
    Haulage,
    M,
    {
        "depart": T(("planned",), "on_road", "change_haulage"),
        "deliver": T(("on_road",), "delivered", "change_haulage", "freight_forwarding.haulage.delivered"),
        "cancel": T(("planned",), "cancelled", "change_haulage", reason=True),
    },
    guards={"deliver": s.guard_deliver_haulage},
    effects={"depart": s.effect_depart_haulage, "deliver": s.effect_deliver_haulage},
)

subcontract_flow = Workflow(
    Subcontract,
    M,
    {
        "done": T(("ordered",), "done", "change_subcontract"),
        "cancel": T(("ordered",), "cancelled", "change_subcontract", reason=True),
    },
    guards={"done": s.guard_done_subcontract},
    effects={"done": s.effect_done_subcontract},
)

claim_flow = Workflow(
    CargoClaim,
    M,
    {
        "file": T(("open",), "filed", "manage_claim", "freight_forwarding.claim.filed"),
        "settle": T(("filed",), "settled", "manage_claim"),
        "reject": T(("open", "filed"), "rejected", "manage_claim", reason=True),
    },
    guards={"file": s.guard_file_claim, "settle": s.guard_settle_claim},
)


def _weight(sender, instance, **kw):
    s.refresh_weight(instance)  # RG08


post_save.connect(_weight, sender=Package, dispatch_uid="ff_package_weight")
