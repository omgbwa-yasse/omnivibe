"""State machines of module 48 (docs/05-etats.md is generated from this file)."""

from omni.vertical import T, Workflow, declare

from . import services as s
from .models import Incident, Lease, OwnerStatement

M = "property_rental"
declare(
    M,
    [
        f"{M}.rent_call.issued",
        f"{M}.rent.paid",
        f"{M}.rent.revised",
        f"{M}.payment.received",
        f"{M}.reminder.sent",
        f"{M}.charges.settled",
        f"{M}.deposit.refunded",
        f"{M}.deposit.refund_overdue",
        f"{M}.lease.ending",
    ],
)

lease_flow = Workflow(
    Lease,
    M,
    {
        "activate": T(("draft",), "active", "activate_lease", f"{M}.lease.activated", "activated_at"),
        "give_notice": T(("active",), "notice", "end_lease", f"{M}.lease.notice_given", reason=True),
        "end": T(("active", "notice"), "ended", "end_lease", f"{M}.lease.ended"),
        "cancel": T(("draft",), "cancelled", "activate_lease", None, reason=True),
    },
    guards={"activate": s.guard_activate, "end": s.guard_end},
    effects={"activate": s.effect_activate, "give_notice": s.effect_notice, "end": s.effect_end},
)

incident_flow = Workflow(
    Incident,
    M,
    {
        "start": T(("open",), "in_progress", "change_incident"),
        "close": T(("open", "in_progress"), "done", "change_incident", f"{M}.incident.closed"),
        "cancel": T(("open", "in_progress"), "cancelled", "change_incident", reason=True),
    },
    effects={"close": s.effect_close_incident},
)

statement_flow = Workflow(
    OwnerStatement,
    M,
    {
        "validate": T(("draft",), "validated", "validate_ownerstatement", f"{M}.statement.validated"),
        "pay": T(("validated",), "paid", "pay_ownerstatement", f"{M}.statement.paid"),
    },
    guards={"validate": s.guard_validate_statement, "pay": s.guard_pay_statement},
)
