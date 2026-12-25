"""Life cycles of module 66 (docs/05-etats.md is generated from these tables)."""
from omni.vertical import T, Workflow, declare

from . import services as s
from .models import (CashSession, CashTransfer, CommitteeSession, Guarantee, Loan, Member, ProvisionRun,
                     SavingsAccount, StandingOrder)

M = "microfinance"
declare(M, ["microfinance.savings.posted", "microfinance.loan.repaid", "microfinance.loan.rescheduled",
            "microfinance.loan.overdue", "microfinance.savings.dormant"])

member_flow = Workflow(Member, M, {
    "admit": T(("candidate",), "active", "admit_member", "microfinance.member.admitted"),
    "suspend": T(("active",), "suspended", "admit_member", reason=True),
    "reinstate": T(("suspended",), "active", "admit_member"),
    "leave": T(("active", "suspended"), "left", "admit_member", "microfinance.member.left", reason=True),
}, guards={"admit": s.guard_admit, "leave": s.guard_leave})

savings_flow = Workflow(SavingsAccount, M, {
    "block": T(("active", "dormant"), "blocked", "block_savingsaccount", reason=True),
    "unblock": T(("blocked",), "active", "block_savingsaccount"),
    "reactivate": T(("dormant",), "active", "block_savingsaccount"),
    "close": T(("active", "dormant"), "closed", "change_savingsaccount", "microfinance.savings.closed", reason=True),
}, guards={"close": s.guard_close_account}, effects={"reactivate": s.reactivate})

loan_flow = Workflow(Loan, M, {
    "submit": T(("draft",), "submitted", "change_loan", "microfinance.loan.submitted"),
    "approve": T(("submitted",), "approved", "approve_loan", "microfinance.loan.approved"),
    "reject": T(("submitted", "approved"), "rejected", "approve_loan", "microfinance.loan.rejected", reason=True),
    "cancel": T(("draft", "submitted", "approved"), "cancelled", "change_loan", reason=True),
    "disburse": T(("approved",), "disbursed", "disburse_loan", "microfinance.loan.disbursed"),
    "close": T(("disbursed",), "closed", "repay_loan", "microfinance.loan.closed"),
    "write_off": T(("disbursed",), "written_off", "write_off_loan", "microfinance.loan.written_off", reason=True),
}, guards={"submit": s.guard_submit, "approve": s.guard_approve, "disburse": s.guard_disburse,
           "write_off": s.guard_write_off},
   effects={"close": s.effect_release, "write_off": s.effect_write_off, "reject": s.effect_refused,
            "cancel": s.effect_refused})

guarantee_flow = Workflow(Guarantee, M, {
    "release": T(("held",), "released", "manage_guarantee", "microfinance.guarantee.released"),
    "realize": T(("held",), "realized", "manage_guarantee", "microfinance.guarantee.realized", reason=True),
}, guards={"release": s.guard_release, "realize": s.guard_realize})

session_flow = Workflow(CashSession, M, {
    "close": T(("open",), "closed", "operate_cash", "microfinance.cash.closed"),
    "validate": T(("closed",), "validated", "validate_cash", "microfinance.cash.validated"),
}, guards={"close": s.guard_close_session, "validate": s.guard_validate_session})

transfer_flow = Workflow(CashTransfer, M, {
    "receive": T(("sent",), "received", "operate_cash"),
    "cancel": T(("sent",), "cancelled", "operate_cash", reason=True),
}, guards={"receive": s.guard_receive_transfer, "cancel": s.guard_cancel_transfer})

committee_flow = Workflow(CommitteeSession, M, {
    "close": T(("open",), "closed", "approve_loan", "microfinance.committee.closed"),
}, guards={"close": s.guard_close_committee})

standing_order_flow = Workflow(StandingOrder, M, {
    "suspend": T(("active",), "suspended", "change_standingorder", reason=True),
    "resume": T(("suspended",), "active", "change_standingorder"),
    "end": T(("active", "suspended"), "ended", "change_standingorder", reason=True),
})

provision_flow = Workflow(ProvisionRun, M, {
    "validate": T(("draft",), "validated", "validate_provisions", "microfinance.provisions.validated"),
}, guards={"validate": s.guard_validate_provisions})
