from omni.vertical import REGISTRY, VResource

from . import services as s
from .models import (AidRequest, AidType, Attendance, Bid, ClosureLine, Contribution, Debt, FundMovement,
                     HandTransfer, Loan, LoanRepayment, Officer, Payout, Penalty, PenaltyType, RankSwap, Session,
                     Tontine, TontineMember)
from .workflows import (aid_flow, debt_flow, loan_flow, member_flow, payout_flow, session_flow, swap_flow,
                        tontine_flow, transfer_flow)

M = "tontines"
B = ["id", "entity_id"]
REF = ["code", "name", "order", "is_active"]
TW = ["code", "name", "share_amount", "frequency", "allocation", "max_hands_per_member", "entry_fee", "late_penalty",
      "absence_penalty", "solidarity_amount", "host_fee", "guarantee_required", "start_date", "venue", "rules"]
MW = ["tontine_id", "contact_id", "hands", "order", "guarantor_id", "heir", "joined_on"]


def res(model, slug, label, group, fields, writable=(), **kw):
    return VResource(model=model, endpoint=f"{M}/{slug}", module=M, label=label, group=group, fields=[*B, *fields],
                     writable=list(writable), **kw)


R = [
    res(Tontine, "tontines", "Tontines", "Tontines", [*TW, "cycle", "previous_id", "status", "status_reason"], TW,
        workflow=tontine_flow, validate=s.validate_tontine, filters={"status", "allocation", "code"},
        actions={"report": s.report, "compute_closing": s.compute_closing, "renew": s.renew,
                 "record_movement": s.record_movement}, action_perms=("view_reports",)),
    res(TontineMember, "members", "Membres", "Tontines",
        [*MW, "entry_fee_paid", "hands_received", "status", "status_reason"], MW, workflow=member_flow,
        validate=s.validate_member, filters={"tontine_id", "status"},
        actions={"pay_entry_fee": s.pay_entry_fee, "settle_debts": s.settle_debts}),
    res(Officer, "officers", "Bureau", "Tontines", ["tontine_id", "member_id", "role", "since", "until"],
        ["tontine_id", "member_id", "role", "since", "until"], validate=s.validate_officer,
        filters={"tontine_id", "role"}),
    res(Session, "sessions", "Séances", "Séances",
        ["tontine_id", "n", "date", "host_id", "venue", "beneficiary_id", "winning_bid", "pot", "collected",
         "penalties", "present", "minutes", "status"], ["date", "host_id", "venue", "minutes"], workflow=session_flow,
        filters={"tontine_id", "status"},
        actions={"contribute": s.contribute, "bid": s.bid, "record_attendance": s.record_attendance},
        action_perms=("collect_session",)),
    res(Attendance, "attendance", "Présences", "Séances", ["session_id", "member_id", "presence", "proxy"],
        filters={"session_id", "member_id", "presence"}),
    res(Contribution, "contributions", "Cotisations", "Séances",
        ["session_id", "member_id", "amount", "penalty", "late", "paid_on", "method", "reference",
         "paid_by_guarantor"], filters={"session_id", "member_id", "late"}),
    res(Penalty, "penalties", "Amendes", "Séances",
        ["tontine_id", "session_id", "member_id", "type_id", "amount", "reason", "paid", "waived"],
        ["tontine_id", "session_id", "member_id", "type_id", "amount", "reason"], validate=s.validate_penalty,
        filters={"tontine_id", "member_id", "paid"}, actions={"pay": s.pay_penalty, "waive": s.waive_penalty}),
    res(Debt, "debts", "Dettes", "Séances",
        ["tontine_id", "member_id", "session_id", "kind", "amount", "settled", "status", "status_reason"],
        workflow=debt_flow, filters={"tontine_id", "member_id", "status", "kind"},
        actions={"write_off": s.write_off_debt}, action_perms=("close_session",)),
    res(Bid, "bids", "Enchères", "Bénéficiaires", ["session_id", "member_id", "amount"], filters={"session_id"}),
    res(Payout, "payouts", "Versements du lot", "Bénéficiaires",
        ["session_id", "member_id", "gross", "bid", "fee", "deductions", "net", "method", "reference", "paid_on",
         "paid_by_id", "status"], workflow=payout_flow, filters={"member_id", "status"}),
    res(HandTransfer, "hand-transfers", "Cessions de main", "Bénéficiaires",
        ["tontine_id", "member_id", "to_contact_id", "price", "reason", "status", "status_reason"],
        ["tontine_id", "member_id", "to_contact_id", "price", "reason"], workflow=transfer_flow,
        validate=s.validate_hand_transfer, filters={"tontine_id", "status"}),
    res(RankSwap, "rank-swaps", "Échanges de rang", "Bénéficiaires",
        ["tontine_id", "first_id", "second_id", "compensation", "status", "status_reason"],
        ["tontine_id", "first_id", "second_id", "compensation"], workflow=swap_flow, validate=s.validate_swap,
        filters={"tontine_id", "status"}),
    res(FundMovement, "fund", "Caisse", "Caisse",
        ["tontine_id", "date", "kind", "amount", "member_id", "session_id", "label"], filters={"tontine_id", "kind"}),
    res(Loan, "loans", "Prêts de la caisse", "Caisse",
        ["tontine_id", "member_id", "amount", "months", "purpose", "guarantor_id", "rate", "interest", "disbursed_on",
         "due_on", "repaid", "approved_by_id", "status", "status_reason"],
        ["tontine_id", "member_id", "amount", "months", "purpose", "guarantor_id"], workflow=loan_flow,
        validate=s.validate_loan, filters={"tontine_id", "member_id", "status"},
        actions={"repay_loan": s.repay_loan}, action_perms=("lend_tontine",)),
    res(LoanRepayment, "loan-repayments", "Remboursements", "Caisse", ["loan_id", "date", "amount", "by_guarantor"],
        filters={"loan_id"}),
    res(AidRequest, "aid", "Aides", "Caisse",
        ["tontine_id", "member_id", "type_id", "amount", "event_date", "details", "document", "status",
         "status_reason"], ["tontine_id", "member_id", "type_id", "amount", "event_date", "details", "document"],
        workflow=aid_flow, validate=s.validate_aid, filters={"tontine_id", "member_id", "status"}),
    res(ClosureLine, "closure", "Clôture du cycle", "Caisse",
        ["tontine_id", "member_id", "contributed", "received", "fund_share", "debts", "balance"],
        filters={"tontine_id"}),
    res(PenaltyType, "penalty-types", "Types d'amende", "Paramétrage", [*REF, "amount", "automatic"],
        [*REF, "amount", "automatic"], filters={"is_active"}),
    res(AidType, "aid-types", "Types d'aide", "Paramétrage", [*REF, "max_amount", "requires_document"],
        [*REF, "max_amount", "requires_document"], filters={"is_active"}),
]
REGISTRY[M].sort(key=lambda r: [x.endpoint for x in R].index(r.endpoint))
urlpatterns = [u for r in R for u in r.urls()]

from . import dashboard  # noqa: E402,F401  (registers the indicators of /apps/tontines)

# Work lists kept in the menu although they belong to a parent record.
from omni.vertical import show_in_menu  # noqa: E402

show_in_menu(M, "sessions", "loans", "penalties", "debts")

# Side menu (docs/menu-lateral.md): the daily lists first.
from omni.vertical import side_menu  # noqa: E402

side_menu("tontines", "sessions", "contributions", "tontines", "fund")
