from omni.vertical import T, Workflow

from . import services as s
from .models import Assembly, Budget, FundCall, Works

M = "condominium"
budget_flow = Workflow(Budget, M, {
    "vote": T(("draft",), "voted", "vote_budget", "condominium.budget.voted"),
    "close": T(("voted",), "closed", "vote_budget"),
}, guards={"vote": s.guard_vote_budget})
call_flow = Workflow(FundCall, M, {
    "issue": T(("draft",), "issued", "issue_fundcall", "condominium.call.issued"),
    "cancel": T(("draft",), "cancelled", "issue_fundcall", reason=True),
}, guards={"issue": s.guard_issue_call}, effects={"issue": s.effect_issue_call})
assembly_flow = Workflow(Assembly, M, {
    "convene": T(("planned",), "convened", "manage_assembly", "condominium.assembly.convened"),
    "hold": T(("convened",), "held", "manage_assembly"),
    "close": T(("held",), "closed", "manage_assembly", "condominium.assembly.closed"),
    "cancel": T(("planned", "convened"), "cancelled", "manage_assembly", reason=True),
}, guards={"convene": s.guard_convene, "hold": s.guard_hold})
works_flow = Workflow(Works, M, {
    "approve": T(("proposed",), "approved", "manage_works", "condominium.works.approved"),
    "start": T(("approved",), "in_progress", "manage_works"),
    "finish": T(("in_progress",), "done", "manage_works"),
    "cancel": T(("proposed", "approved"), "cancelled", "manage_works", reason=True),
}, guards={"approve": s.guard_approve_works})
