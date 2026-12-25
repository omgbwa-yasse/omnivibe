"""Life cycles of module 67 (docs/05-etats.md is generated from these tables)."""
from omni.vertical import T, Workflow

from . import services as s
from .models import Certificate, Claim, Complaint, Mandate, Policy, Quote, Remittance

M = "insurance_brokerage"
quote_flow = Workflow(Quote, M, {
    "accept": T(("open",), "accepted", "change_quote"),
    "lose": T(("open",), "lost", "change_quote", reason=True),
})
mandate_flow = Workflow(Mandate, M, {
    "revoke": T(("active",), "revoked", "change_policy", reason=True),
})
policy_flow = Workflow(Policy, M, {
    "issue": T(("draft",), "issued", "issue_policy", "insurance_brokerage.policy.issued"),
    "activate": T(("issued", "suspended"), "active", "issue_policy", "insurance_brokerage.policy.activated"),
    "suspend": T(("active",), "suspended", "change_policy", "insurance_brokerage.policy.suspended", reason=True),
    "expire": T(("active", "suspended"), "expired", "change_policy", "insurance_brokerage.policy.expired"),
    "mark_renewed": T(("active", "expired"), "renewed", "add_policy"),
    "cancel": T(("draft", "issued", "active", "suspended"), "cancelled", "cancel_policy",
                "insurance_brokerage.policy.cancelled", reason=True),
}, guards={"issue": s.guard_issue, "activate": s.guard_activate}, effects={"issue": s.effect_issue,
                                                                           "cancel": s.effect_cancel})
certificate_flow = Workflow(Certificate, M, {
    "cancel": T(("valid",), "cancelled", "issue_policy", reason=True),
})
remittance_flow = Workflow(Remittance, M, {
    "send": T(("draft",), "sent", "send_remittance", "insurance_brokerage.remittance.sent"),
    "settle": T(("sent",), "settled", "send_remittance"),
}, effects={"send": s.effect_send})
claim_flow = Workflow(Claim, M, {
    "send": T(("declared",), "sent", "change_claim", "insurance_brokerage.claim.sent"),
    "assess": T(("sent",), "expertise", "change_claim"),
    "settle": T(("sent", "expertise"), "settled", "change_claim", "insurance_brokerage.claim.settled"),
    "reject": T(("sent", "expertise"), "rejected", "change_claim", reason=True),
    "close": T(("settled", "rejected"), "closed", "change_claim"),
}, guards={"send": s.guard_send_claim, "settle": s.guard_settle, "close": s.guard_close_claim})
complaint_flow = Workflow(Complaint, M, {
    "acknowledge": T(("received",), "acknowledged", "handle_complaint"),
    "answer": T(("received", "acknowledged"), "answered", "handle_complaint", "insurance_brokerage.complaint.answered"),
    "close": T(("answered",), "closed", "handle_complaint"),
}, guards={"acknowledge": s.guard_acknowledge, "answer": s.guard_answer})
