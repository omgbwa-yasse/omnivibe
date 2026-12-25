from omni.vertical import T, Workflow, declare

from . import services as s
from .models import Bill, ClientCheck, EngagementLetter, Matter, TimeEntry

M = "professional_firm"
declare(M, ["professional_firm.trust.posted", "professional_firm.deadline.reminder"])
matter_flow = Workflow(Matter, M, {
    "open": T(("intake",), "open", "open_matter", "professional_firm.matter.opened"),
    "suspend": T(("open",), "suspended", "change_matter", reason=True),
    "resume": T(("suspended",), "open", "change_matter"),
    "close": T(("open", "suspended"), "closed", "close_matter", "professional_firm.matter.closed"),
    "archive": T(("closed",), "archived", "close_matter"),
}, guards={"open": s.guard_open, "close": s.guard_close})
time_flow = Workflow(TimeEntry, M, {
    "approve": T(("draft",), "approved", "approve_timeentry"),
    "write_off": T(("draft", "approved"), "written_off", "approve_timeentry", reason=True),
}, guards={"approve": s.guard_approve_time})
check_flow = Workflow(ClientCheck, M, {
    "approve": T(("pending",), "approved", "change_clientcheck", "professional_firm.client.identified"),
    "refuse": T(("pending",), "refused", "change_clientcheck", reason=True),
}, guards={"approve": s.guard_approve_check})
letter_flow = Workflow(EngagementLetter, M, {
    "send": T(("draft",), "sent", "change_engagementletter"),
    "sign": T(("draft", "sent"), "signed", "change_engagementletter", "professional_firm.engagement.signed"),
    "terminate": T(("signed",), "terminated", "change_engagementletter", reason=True),
}, guards={"sign": s.guard_sign_letter})
bill_flow = Workflow(Bill, M, {
    "issue": T(("draft",), "issued", "issue_bill", "professional_firm.bill.issued"),
    "cancel": T(("draft",), "cancelled", "change_bill", reason=True),
}, guards={"issue": s.guard_issue}, effects={"issue": s.effect_issue})
