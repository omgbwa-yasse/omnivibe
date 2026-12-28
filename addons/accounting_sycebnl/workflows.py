from omni.vertical import T, Workflow

from . import services as s
from .models import Grant

M = "accounting_sycebnl"
grant_flow = Workflow(
    Grant,
    M,
    {
        "activate": T(("draft",), "active", "manage_grant", "accounting_sycebnl.grant.activated"),
        "close": T(("active",), "closed", "manage_grant", "accounting_sycebnl.grant.closed"),
    },
    guards={"close": s.guard_close},
)
