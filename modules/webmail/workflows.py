"""Life cycle of an e-mail account (docs/05-etats.md)."""

from omni.vertical import T, Workflow, declare

from . import services as s
from .models import EmailAccount

M = "webmail"
P = "webmail."

declare(M, [P + "message.received", P + "message.sent", P + "message.failed", P + "duplicate.found",
            P + "account.failed"])

account_flow = Workflow(EmailAccount, M, {
    "pause": T(("active", "error"), "paused", "view_emailaccount", P + "account.paused", reason=True),
    "resume": T(("paused", "error"), "active", "view_emailaccount", P + "account.resumed"),
}, guards={"pause": s.guard_account, "resume": s.guard_account})
