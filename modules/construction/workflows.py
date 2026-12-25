from omni.vertical import T, Workflow

from . import services as s
from .models import Estimate, ProgressStatement, Site, Subcontract

M = "construction"

site_flow = Workflow(Site, M, {
    "start": T(("planned",), "in_progress", "manage_site", "construction.site.started"),
    "suspend": T(("in_progress",), "suspended", "manage_site", "construction.site.suspended", reason=True),
    "resume": T(("suspended",), "in_progress", "manage_site"),
    "receive": T(("in_progress",), "received", "accept_site", "construction.site.received"),
    "close": T(("received",), "closed", "accept_site", "construction.site.closed"),
}, guards={"start": s.guard_start, "close": s.guard_close}, effects={"receive": s.effect_receive})
estimate_flow = Workflow(Estimate, M, {
    "send": T(("draft",), "sent", "change_estimate", "construction.estimate.sent"),
    "accept": T(("sent",), "accepted", "accept_estimate", "construction.estimate.accepted"),
    "refuse": T(("sent",), "refused", "accept_estimate", reason=True),
}, guards={"send": s.guard_send}, effects={"accept": s.effect_accept})
statement_flow = Workflow(ProgressStatement, M, {
    "validate": T(("draft",), "validated", "validate_progressstatement", "construction.statement.validated"),
    "invoice": T(("validated",), "invoiced", "invoice_progressstatement", "construction.statement.invoiced"),
}, guards={"validate": s.guard_validate_statement}, effects={"invoice": s.effect_invoice_statement})
subcontract_flow = Workflow(Subcontract, M, {
    "activate": T(("draft",), "active", "manage_subcontract", "construction.subcontract.activated"),
    "complete": T(("active",), "completed", "manage_subcontract"),
    "terminate": T(("draft", "active"), "terminated", "manage_subcontract", reason=True),
}, guards={"activate": s.guard_subcontract})
