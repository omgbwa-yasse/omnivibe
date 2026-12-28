from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.vertical import REGISTRY, VResource

from . import services as s
from .models import (AccountingRule, Beneficiary, Branch, CashDesk, CashSession, CashTransfer, CommitteeDecision,
                     CommitteeSession, CreditAnalysis, EconomicSector, GroupMembership, Guarantee, GuaranteeType,
                     Installment, Loan, LoanProduct, LoanPurpose, Member, ProvisionLine, ProvisionRun, RecoveryAction,
                     Repayment, Rescheduling, SavingsAccount, SavingsProduct, SavingsTransaction, ShareTransaction,
                     StandingOrder)
from .workflows import (committee_flow, guarantee_flow, loan_flow, member_flow, provision_flow, savings_flow,
                        session_flow, standing_order_flow, transfer_flow)

M = "microfinance"
REF = ["code", "name", "order", "is_active"]
BASE = ["id", "entity_id"]
SP = ["kind", "annual_rate", "min_balance", "term_months", "monthly_fee", "withdrawal_fee",
      "early_withdrawal_penalty", "auto_renew"]
LP = ["method", "frequency", "target", "annual_rate", "fee_rate", "insurance_rate", "min_amount", "max_amount",
      "max_term_months", "max_grace_periods", "guarantee_ratio", "savings_ratio", "late_daily_rate"]
MB = ["contact_id", "kind", "branch_id", "officer_id", "joined_on", "gender", "birth_date", "sector_id", "occupation",
      "monthly_income", "is_insider"]
LO = ["member_id", "product_id", "branch_id", "officer_id", "purpose_type_id", "amount", "term_months", "frequency",
      "grace_periods", "purpose", "first_due", "officer_notes"]
AN = ["loan_id", "visit_on", "business_revenue", "business_expenses", "household_expenses", "other_debts", "opinion",
      "notes"]


def res(model, slug, label, fields, writable=(), **kw):
    return VResource(model=model, endpoint=f"{M}/{slug}", module=M, label=label, fields=[*BASE, *fields],
                     writable=list(writable), **kw)


R = [
    # SD01 reference data
    res(Branch, "branches", "Agences", [*REF, "address", "manager_id", "opened_on"],
        [*REF, "address", "manager_id", "opened_on"], filters={"is_active"},
        actions={"portfolio": s.branch_portfolio, "aging": s.branch_aging}, action_perms=("view_reports",)),
    res(EconomicSector, "sectors", "Secteurs d'activité", REF, REF, filters={"is_active"}),
    res(LoanPurpose, "loan-purposes", "Objets de crédit", [*REF, "sector_id"], [*REF, "sector_id"],
        filters={"is_active", "sector_id"}),
    res(GuaranteeType, "guarantee-types", "Types de garantie", [*REF, "behaviour", "haircut", "requires_document"],
        [*REF, "behaviour", "haircut", "requires_document"], filters={"is_active", "behaviour"}),
    res(AccountingRule, "accounting-rules", "Schémas comptables",
        [*REF, "operation", "journal_code", "debit_account", "credit_account"],
        [*REF, "operation", "journal_code", "debit_account", "credit_account"], filters={"operation", "is_active"}),
    res(SavingsProduct, "savings-products", "Produits d'épargne", [*REF, *SP], [*REF, *SP], filters={"kind", "is_active"}),
    res(LoanProduct, "loan-products", "Produits de crédit", [*REF, *LP], [*REF, *LP],
        filters={"method", "frequency", "is_active"}),
    # SD02 members
    res(Member, "members", "Sociétaires",
        ["number", *MB, "share_capital", "status", "exit_kind", "left_on", "status_reason"], MB,
        workflow=member_flow, validate=s.validate_member,
        filters={"kind", "number", "contact_id", "status", "branch_id", "officer_id", "is_insider"},
        actions={"position": s.member_position, "subscribe_shares": s.subscribe_shares}),
    res(GroupMembership, "group-members", "Membres des groupes", ["group_id", "member_id", "role", "joined_on",
                                                                  "left_on"],
        ["group_id", "member_id", "role", "joined_on", "left_on"], validate=s.validate_group_membership,
        filters={"group_id", "member_id"}),
    res(Beneficiary, "beneficiaries", "Ayants droit", ["member_id", "name", "relationship", "phone", "share"],
        ["member_id", "name", "relationship", "phone", "share"], validate=s.validate_beneficiary,
        filters={"member_id"}),
    res(ShareTransaction, "share-moves", "Parts sociales", ["member_id", "date", "kind", "count", "amount",
                                                            "reference"], filters={"member_id", "kind"}),
    # SD04 cash
    res(CashDesk, "cash-desks", "Guichets", [*REF, "branch_id", "max_cash", "is_vault"],
        [*REF, "branch_id", "max_cash", "is_vault"], filters={"branch_id", "is_active"}),
    res(CashSession, "cash-sessions", "Journées de caisse",
        ["desk_id", "teller_id", "date", "opening_cash", "cash_in", "cash_out", "counted_cash", "difference",
         "status", "status_reason", "validated_by_id"], ["desk_id", "teller_id", "date", "opening_cash"],
        workflow=session_flow, validate=s.validate_session, filters={"desk_id", "teller_id", "status", "date"}),
    res(CashTransfer, "cash-transfers", "Transferts de caisse",
        ["from_session_id", "to_desk_id", "to_session_id", "amount", "status", "status_reason"],
        ["from_session_id", "to_desk_id", "amount"], workflow=transfer_flow, validate=s.validate_transfer,
        filters={"from_session_id", "to_desk_id", "status"}),
    # SD03 savings
    res(SavingsAccount, "savings", "Comptes d'épargne",
        ["number", "member_id", "co_holder_id", "product_id", "opened_on", "maturity", "balance", "pledged",
         "last_activity", "status", "status_reason"], ["member_id", "co_holder_id", "product_id", "opened_on"],
        workflow=savings_flow, validate=s.validate_savings, filters={"member_id", "status", "product_id", "number"},
        actions={"deposit": s.deposit, "withdraw": s.withdraw, "break_deposit": s.break_deposit},
        action_perms=("post_savings",)),
    res(SavingsTransaction, "savings-transactions", "Opérations d'épargne",
        ["account_id", "date", "kind", "amount", "balance_after", "reference", "session_id", "reversal_of_id"],
        filters={"account_id", "kind", "session_id", "date"}, actions={"reverse": s.reverse_transaction},
        action_perms=("reverse_operation",)),
    res(StandingOrder, "standing-orders", "Ordres permanents", ["account_id", "loan_id", "status", "status_reason",
                                                                "last_run"],
        ["account_id", "loan_id"], workflow=standing_order_flow, validate=s.validate_standing_order,
        filters={"account_id", "loan_id", "status"}),
    # SD05–SD08 credit
    res(Loan, "loans", "Crédits",
        ["number", *LO, "annual_rate", "fees", "insurance", "effective_rate", "disbursed_on",
         "disbursement_account_id", "committee_decision_id", "approved_by_id", "restructured_count", "recovered",
         "status", "status_reason"], LO, workflow=loan_flow, validate=s.validate_loan,
        numbering={"setting": "numbering.loan_pattern", "name": "loan"},
        filters={"member_id", "status", "product_id", "number", "branch_id", "officer_id"},
        actions={"repay": s.repay, "schedule": s.schedule_view, "reschedule": s.reschedule},
        action_perms=("repay_loan", "reschedule_loan")),
    res(CreditAnalysis, "analyses", "Analyses de crédit", [*AN, "capacity"], AN, validate=s.validate_analysis,
        filters={"loan_id", "opinion"}),
    res(CommitteeSession, "committees", "Comités de crédit",
        ["number", "branch_id", "date", "attendees", "minutes", "status", "status_reason"],
        ["branch_id", "date", "attendees", "minutes"], workflow=committee_flow, validate=s.validate_committee,
        filters={"branch_id", "status"}, actions={"decide": s.decide}),
    res(CommitteeDecision, "decisions", "Décisions du comité",
        ["session_id", "loan_id", "decision", "approved_amount", "approved_term", "conditions"],
        filters={"session_id", "loan_id", "decision"}),
    res(Installment, "installments", "Échéances",
        ["loan_id", "n", "due_date", "principal", "interest", "paid_principal", "paid_interest", "paid_penalty",
         "paid_on"], filters={"loan_id"}),
    res(Guarantee, "guarantees", "Garanties",
        ["loan_id", "type_id", "kind", "description", "value", "retained_value", "document_ref", "guarantor_id",
         "savings_account_id", "status", "status_reason", "realized_amount"],
        ["loan_id", "type_id", "description", "value", "document_ref", "guarantor_id", "savings_account_id"],
        workflow=guarantee_flow, validate=s.validate_guarantee, filters={"loan_id", "kind", "status"}),
    res(Repayment, "repayments", "Remboursements",
        ["loan_id", "date", "kind", "amount", "penalty", "interest", "principal", "channel", "session_id",
         "reversal_of_id"], filters={"loan_id", "channel", "kind", "session_id"},
        actions={"reverse": s.reverse_repayment}, action_perms=("reverse_operation",)),
    # SD09 restructuring and recovery
    res(Rescheduling, "reschedulings", "Restructurations",
        ["loan_id", "date", "reason", "days_past_due", "outstanding_principal", "capitalized_interest",
         "new_term_months", "first_due"], filters={"loan_id"}),
    res(RecoveryAction, "recovery-actions", "Actions de recouvrement",
        ["loan_id", "date", "kind", "result", "promise_on", "promise_amount", "promise_kept", "next_action_on"],
        ["loan_id", "date", "kind", "result", "promise_on", "promise_amount", "next_action_on"],
        validate=s.validate_recovery, filters={"loan_id", "kind", "promise_kept"}),
    # SD10 provisions
    res(ProvisionRun, "provision-runs", "Arrêtés des provisions",
        ["date", "outstanding", "at_risk", "provisions", "previous", "change", "status", "status_reason"], ["date"],
        workflow=provision_flow, validate=s.validate_provision_run, filters={"status"},
        actions={"compute": s.compute_provisions}, action_perms=("validate_provisions",)),
    res(ProvisionLine, "provision-lines", "Lignes de provision",
        ["run_id", "loan_id", "days_past_due", "loan_class", "restructured", "outstanding", "rate", "provision"],
        filters={"run_id", "loan_class", "restructured"}),
]

GROUPS = [
    ("Sociétaires", ["members", "group-members", "beneficiaries", "share-moves"]),
    ("Épargne", ["savings", "savings-transactions", "standing-orders"]),
    ("Caisse", ["cash-sessions", "cash-transfers"]),
    ("Crédit", ["loans", "analyses", "guarantees", "committees", "decisions", "installments", "repayments"]),
    ("Recouvrement et provisions", ["recovery-actions", "reschedulings", "provision-runs", "provision-lines"]),
    ("Paramétrage", ["branches", "cash-desks", "savings-products", "loan-products", "sectors", "loan-purposes",
                     "guarantee-types", "accounting-rules"]),
]
ORDER = [slug for _g, slugs in GROUPS for slug in slugs]
for r in R:
    r.group = next(g for g, slugs in GROUPS if r.endpoint.split("/", 1)[1] in slugs)
R.sort(key=lambda r: ORDER.index(r.endpoint.split("/", 1)[1]))
REGISTRY[M].sort(key=lambda r: ORDER.index(r.endpoint.split("/", 1)[1]))   # order of the generic screens


@csrf_exempt
def report_view(request, code: str):
    """GET /microfinance/reports/<R03>?entity=…&start_on=…&end_on=…&by=… — R01, R03–R10."""
    from omni.api import _auth
    from omni.vertical import _error
    if denied := _auth(request):
        return denied
    try:
        entity_id = int(request.GET.get("entity") or request.headers.get("X-Omni-Entity") or 0)
        data = s.run_report(code.upper(), entity_id=entity_id, actor=request.user, data=request.GET.dict())
    except Exception as exc:  # noqa: BLE001 — rights and rule errors become 403 / 422
        return _error(exc)
    return JsonResponse({"code": code.upper(), "result": data}, json_dumps_params={"default": str})


urlpatterns = [u for r in R for u in r.urls()] + [path(f"{M}/reports/<slug:code>", report_view)]

from . import dashboard  # noqa: E402,F401  (registers the indicators of /apps/microfinance)

# Side menu (docs/menu-lateral.md): the daily lists first.
from omni.vertical import side_menu  # noqa: E402

side_menu("microfinance", "members", "savings", "loans", "cash-sessions")
