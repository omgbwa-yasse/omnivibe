"""Life cycles of module 98 (docs/05-etats.md is generated from these tables)."""
from omni.vertical import T, Workflow, declare

from . import services as s
from .models import Agent, CommissionStatement, Exchange, FloatRequest, Settlement, TillCount, Transfer, TransferAmendment

M = "money_transfer"
declare(M, ["money_transfer.float.low", "money_transfer.float.high", "money_transfer.transfer.blocked",
            "money_transfer.transfer.expired", "money_transfer.rate.published"])

transfer_flow = Workflow(Transfer, M, {
    "hold": T(("draft",), "on_hold", "send_transfer", "money_transfer.transfer.held", reason=True),
    "release": T(("draft", "on_hold"), "available", "send_transfer", "money_transfer.transfer.available"),
    "pay": T(("available",), "paid", "pay_transfer", "money_transfer.transfer.paid"),
    "cancel": T(("available", "on_hold"), "cancelled", "cancel_transfer", "money_transfer.transfer.cancelled",
                reason=True),
    "reject": T(("on_hold",), "rejected", "review_transfer", reason=True),
}, guards={"release": s.guard_release}, effects={"cancel": s.effect_cancel, "reject": s.effect_cancel})

agent_flow = Workflow(Agent, M, {
    "suspend": T(("active",), "suspended", "manage_network", "money_transfer.agent.suspended", reason=True),
    "reactivate": T(("suspended",), "active", "manage_network"),
    "terminate": T(("active", "suspended"), "terminated", "manage_network", reason=True),
}, guards={"terminate": s.guard_terminate}, effects={"suspend": s.effect_suspend, "reactivate": s.effect_reactivate})

request_flow = Workflow(FloatRequest, M, {
    "approve": T(("requested",), "approved", "manage_network"),
    "refuse": T(("requested", "approved"), "refused", "manage_network", reason=True),
    "execute": T(("approved",), "done", "manage_network", "money_transfer.float.moved"),
}, guards={"approve": s.guard_approve_request, "execute": s.guard_execute_request})

count_flow = Workflow(TillCount, M, {
    "validate": T(("counted",), "validated", "manage_network"),
}, guards={"validate": s.guard_validate_count})

amendment_flow = Workflow(TransferAmendment, M, {
    "apply": T(("requested",), "applied", "review_transfer", "money_transfer.transfer.amended"),
    "refuse": T(("requested",), "refused", "review_transfer", reason=True),
}, guards={"apply": s.guard_apply_amendment})

exchange_flow = Workflow(Exchange, M, {
    "cancel": T(("done",), "cancelled", "cancel_transfer", reason=True),
}, guards={"cancel": s.guard_cancel_exchange})

statement_flow = Workflow(CommissionStatement, M, {
    "approve": T(("draft",), "approved", "manage_commissions"),
    "pay": T(("approved",), "paid", "manage_commissions", "money_transfer.commission.paid"),
}, guards={"approve": s.guard_approve_statement})

settlement_flow = Workflow(Settlement, M, {
    "confirm": T(("draft",), "confirmed", "manage_commissions"),
    "settle": T(("confirmed",), "settled", "manage_commissions", "money_transfer.settlement.settled"),
}, guards={"settle": s.guard_settle})
