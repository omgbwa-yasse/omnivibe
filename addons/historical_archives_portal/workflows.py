"""Life cycles of the portal add-on: online reader account and online request (docs/05-etats.md)."""

from omni.vertical import T, Workflow, declare

from . import services as s
from .models import PortalAccount, PortalRequest

M = "historical_archives_portal"
P = M + "."
declare(M, [P + "account.registered", P + "request.submitted"])   # emitted by the public API

account_flow = Workflow(PortalAccount, M, {
    "validate": T(("pending",), "validated", "validate_portalaccount", P + "account.validated"),
    "activate": T(("pending", "validated"), "active", "validate_portalaccount", P + "account.activated"),
    "reject": T(("pending", "validated"), "rejected", "validate_portalaccount", P + "account.rejected",
                reason=True),
    "close": T(("active",), "closed", "validate_portalaccount", reason=True),
}, guards={"activate": s.guard_activate})

request_flow = Workflow(PortalRequest, M, {
    "accept": T(("submitted",), "accepted", "handle_portalrequest", P + "request.accepted"),
    "refuse": T(("submitted",), "refused", "handle_portalrequest", P + "request.refused", reason=True),
}, guards={"accept": s.guard_accept})
