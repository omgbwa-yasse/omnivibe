"""Life cycles of module 142 (docs/05-etats.md): lead, opportunity, activity, sequence enrollment."""

from omni.vertical import T, Workflow, declare

from . import services as s
from .models import Activity, Enrollment, Lead, Opportunity

M = "crm"
# Emitted by services and actions, not by transitions.
declare(M, ["crm.lead.created", "crm.lead.merged", "crm.lead.assigned", "crm.opportunity.created",
            "crm.opportunity.stage_changed", "crm.opportunity.quoted", "crm.opportunity.stalled",
            "crm.activity.overdue", "crm.sequence.finished"])

lead_flow = Workflow(
    Lead,
    M,
    {
        "mark_contacted": T(("new",), "contacted", "change_lead"),
        "qualify": T(("new", "contacted"), "qualified", "change_lead", "crm.lead.qualified", "qualified_at"),
        "convert": T(("new", "contacted", "qualified"), "converted", "convert_lead", "crm.lead.converted"),
        "disqualify": T(("new", "contacted", "qualified"), "disqualified", "change_lead", "crm.lead.disqualified",
                        reason=True),
        "reopen": T(("disqualified",), "new", "change_lead"),
    },
    guards={"convert": s.guard_convert},
    effects={"convert": s.effect_convert},
)

opportunity_flow = Workflow(
    Opportunity,
    M,
    {
        "win": T(("open",), "won", "close_opportunity", "crm.opportunity.won"),
        "lose": T(("open",), "lost", "close_opportunity", "crm.opportunity.lost", reason=True),
        "reopen": T(("won", "lost"), "open", "reopen_opportunity", "crm.opportunity.reopened"),
    },
    guards={"lose": s.guard_lose},
    effects={"win": s.effect_win, "lose": s.effect_lose, "reopen": s.effect_reopen},
)

activity_flow = Workflow(
    Activity,
    M,
    {
        "done": T(("planned",), "done", "change_activity", "crm.activity.done"),
        "cancel": T(("planned",), "cancelled", "change_activity", reason=True),
    },
    effects={"done": s.effect_done, "cancel": s.effect_cancel_activity},
)

enrollment_flow = Workflow(
    Enrollment,
    M,
    {"stop": T(("active",), "stopped", "change_enrollment", reason=True)},
    effects={"stop": s.effect_stop},
)
