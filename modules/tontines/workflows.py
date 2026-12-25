"""Life cycles of module 99 (docs/05-etats.md is generated from these tables)."""
from omni.vertical import T, Workflow, declare

from . import services as s
from .models import AidRequest, Debt, HandTransfer, Loan, Payout, RankSwap, Session, Tontine, TontineMember

M = "tontines"
declare(M, ["tontines.session.beneficiary", "tontines.session.reminder", "tontines.loan.defaulted"])

tontine_flow = Workflow(Tontine, M, {
    "start": T(("draft",), "running", "change_tontine", "tontines.tontine.started"),
    "suspend": T(("running",), "suspended", "close_session", reason=True),
    "resume": T(("suspended",), "running", "close_session"),
    "close": T(("running",), "closed", "close_session", "tontines.tontine.closed"),
}, guards={"start": s.guard_start, "close": s.guard_close_tontine}, effects={"close": s.effect_close_tontine})

member_flow = Workflow(TontineMember, M, {
    "exclude": T(("active",), "excluded", "close_session", "tontines.member.excluded", reason=True),
    "leave": T(("active",), "left", "close_session", reason=True),
}, guards={"exclude": s.guard_exclude, "leave": s.guard_exclude})

session_flow = Workflow(Session, M, {
    "open": T(("planned",), "open", "collect_session"),
    "close": T(("planned", "open"), "closed", "close_session", "tontines.session.closed"),
}, guards={"close": s.guard_close}, effects={"close": s.effect_close})

payout_flow = Workflow(Payout, M, {
    "pay": T(("due",), "paid", "pay_pot", "tontines.pot.paid"),
}, guards={"pay": s.guard_pay_payout})

debt_flow = Workflow(Debt, M, {
    "to_guarantor": T(("open",), "guarantor", "close_session", reason=True),
})

transfer_flow = Workflow(HandTransfer, M, {
    "approve": T(("requested",), "approved", "close_session", "tontines.hand.transferred"),
    "refuse": T(("requested",), "refused", "close_session", reason=True),
}, guards={"approve": s.guard_approve_transfer})

swap_flow = Workflow(RankSwap, M, {
    "approve": T(("requested",), "approved", "close_session"),
    "refuse": T(("requested",), "refused", "close_session", reason=True),
}, guards={"approve": s.guard_approve_swap})

loan_flow = Workflow(Loan, M, {
    "approve": T(("requested",), "approved", "lend_tontine"),
    "refuse": T(("requested", "approved"), "refused", "lend_tontine", reason=True),
    "disburse": T(("approved",), "disbursed", "lend_tontine", "tontines.loan.disbursed"),
    "repay": T(("disbursed",), "repaid", "lend_tontine"),
}, guards={"approve": s.guard_approve_loan, "disburse": s.guard_disburse})

aid_flow = Workflow(AidRequest, M, {
    "approve": T(("requested",), "approved", "lend_tontine"),
    "refuse": T(("requested", "approved"), "refused", "lend_tontine", reason=True),
    "pay": T(("approved",), "paid", "lend_tontine", "tontines.aid.paid"),
}, guards={"approve": s.guard_approve_aid, "pay": s.guard_pay_aid})
