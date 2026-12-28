from omni.vertical import T, Workflow

from . import services as s
from .models import (
    Activity,
    Association,
    DuesCall,
    Election,
    Investiture,
    LegalFiling,
    Meeting,
    Member,
    Payment,
    Remittance,
    SolidarityRequest,
    Statute,
)

M = "associations"

association_flow = Workflow(
    Association,
    M,
    {
        "activate": T(("draft", "suspended"), "active", "manage_association", "associations.association.activated"),
        "suspend": T(("active",), "suspended", "manage_association", reason=True),
        "dissolve": T(("draft", "active", "suspended"), "dissolved", "manage_association",
                      "associations.association.dissolved", reason=True),
    },
    guards={"activate": s.guard_activate},
)
statute_flow = Workflow(
    Statute, M, {"adopt": T(("draft",), "in_force", "manage_association", "associations.statute.adopted")},
    guards={"adopt": s.guard_adopt_statute},
)
member_flow = Workflow(
    Member,
    M,
    {
        "admit": T(("applicant",), "active", "admit_member", "associations.member.admitted"),
        "reject": T(("applicant",), "rejected", "admit_member", reason=True),
        "suspend": T(("active",), "suspended", "admit_member", "associations.member.suspended", reason=True),
        "reinstate": T(("suspended",), "active", "admit_member"),
        "resign": T(("active", "suspended"), "resigned", "change_member", "associations.member.left", reason=True),
        "exclude": T(("active", "suspended"), "excluded", "admit_member", "associations.member.left", reason=True),
        "decease": T(("active", "suspended"), "deceased", "admit_member", "associations.member.deceased"),
    },
    guards={"admit": s.guard_admit},
)
call_flow = Workflow(
    DuesCall,
    M,
    {
        "issue": T(("draft",), "issued", "manage_dues", "associations.dues.issued"),
        "close": T(("issued",), "closed", "manage_dues"),
    },
    guards={"issue": s.guard_issue_call},
)
payment_flow = Workflow(
    Payment, M,
    {"cancel": T(("recorded",), "cancelled", "cancel_payment", "associations.payment.cancelled", reason=True)},
)
meeting_flow = Workflow(
    Meeting,
    M,
    {
        "convene": T(("planned",), "convened", "manage_meeting", "associations.meeting.convened"),
        "open": T(("convened",), "held", "manage_meeting"),
        "close": T(("held",), "closed", "manage_meeting", "associations.meeting.closed"),
        "cancel": T(("planned", "convened"), "cancelled", "manage_meeting", reason=True),
    },
    guards={"convene": s.guard_convene, "open": s.guard_open, "close": s.guard_close},
)
election_flow = Workflow(
    Election,
    M,
    {
        "start_vote": T(("open",), "voting", "manage_meeting"),
        "proclaim": T(("voting",), "proclaimed", "manage_meeting", "associations.election.proclaimed"),
        "cancel": T(("open", "voting"), "cancelled", "manage_meeting", reason=True),
    },
    guards={"proclaim": s.guard_proclaim},
)
aid_flow = Workflow(
    SolidarityRequest,
    M,
    {
        "approve": T(("submitted",), "approved", "decide_aid", "associations.aid.approved"),
        "reject": T(("submitted",), "rejected", "decide_aid", reason=True),
        "pay": T(("approved",), "paid", "pay_aid", "associations.aid.paid"),
    },
    guards={"approve": s.guard_approve_aid},
    effects={"pay": s.effect_pay_aid},
)
activity_flow = Workflow(
    Activity,
    M,
    {
        "start": T(("planned",), "running", "change_activity"),
        "finish": T(("running",), "done", "change_activity"),
        "cancel": T(("planned", "running"), "cancelled", "change_activity"),
    },
)
remittance_flow = Workflow(
    Remittance, M, {"pay": T(("due",), "paid", "manage_dues", "associations.remittance.paid")},
    effects={"pay": s.effect_pay_remittance},
)
filing_flow = Workflow(
    LegalFiling,
    M,
    {
        "file": T(("todo",), "filed", "manage_association", stamp="filed_on"),
        "accept": T(("filed",), "accepted", "manage_association"),
    },
)
investiture_flow = Workflow(
    Investiture,
    M,
    {
        "invest": T(("proposed",), "invested", "invest_candidate", "associations.candidate.invested"),
        "reject": T(("proposed",), "rejected", "invest_candidate", reason=True),
        "withdraw": T(("proposed", "invested"), "withdrawn", "invest_candidate", reason=True),
    },
)
