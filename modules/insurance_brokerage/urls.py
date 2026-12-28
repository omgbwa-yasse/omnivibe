from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.vertical import REGISTRY, VResource

from . import services as s
from .models import (Branch, Certificate, Claim, ClaimDocument, ClaimDocumentType, ClaimPayment, CommissionRate,
                     Complaint, CoverageType, Endorsement, InsuredItem, Insurer, Introducer, IntroducerCommission,
                     Mandate, Offer, Policy, PolicyCover, PremiumInstallment, PremiumPayment, Quote, Remittance)
from .workflows import (certificate_flow, claim_flow, complaint_flow, mandate_flow, policy_flow, quote_flow,
                        remittance_flow)

M = "insurance_brokerage"
B = ["id", "entity_id"]
REF = ["code", "name", "order", "is_active"]
PW = ["insurer_number", "client_id", "insurer_id", "branch_id", "risk", "sum_insured", "start", "end",
      "net_premium", "fees", "tacit_renewal", "introducer_id", "installments"]
CW = ["policy_id", "occurred_on", "declared_on", "description", "estimated", "insurer_reference", "item_id",
      "third_party", "expert", "expert_report_on"]


def res(model, slug, label, group, fields, writable=(), **kw):
    return VResource(model=model, endpoint=f"{M}/{slug}", module=M, label=label, group=group, fields=[*B, *fields],
                     writable=list(writable), **kw)


R = [
    res(Policy, "policies", "Polices", "Polices",
        ["number", *PW, "tax", "total_premium", "commission", "invoice_number", "paid", "refund", "cancelled_on",
         "previous_id", "status", "status_reason"], PW, workflow=policy_flow, validate=s.validate_policy,
        numbering={"setting": "numbering.policy_pattern", "name": "policy"},
        filters={"status", "client_id", "insurer_id", "branch_id", "number", "introducer_id"},
        actions={"collect": s.collect_premium, "endorse": s.endorse, "renew": s.renew,
                 "issue_certificate": s.issue_certificate, "report": s.report_action},
        action_perms=("collect_policy", "view_reports"),
        # Renewals are planned on the end date; the buttons only show once the policy is issued.
        calendar="end",
        action_states={"collect": ("issued", "active", "suspended"), "endorse": ("issued", "active"),
                       "renew": ("active", "expired"), "issue_certificate": ("issued", "active")}),
    res(PolicyCover, "covers", "Garanties", "Polices", ["policy_id", "coverage_id", "limit", "deductible", "premium"],
        ["policy_id", "coverage_id", "limit", "deductible", "premium"], validate=s.validate_cover,
        filters={"policy_id"}),
    res(InsuredItem, "items", "Objets assurés", "Polices",
        ["policy_id", "kind", "identifier", "description", "value", "added_on", "removed_on"],
        ["policy_id", "kind", "identifier", "description", "value", "added_on", "removed_on"],
        validate=s.validate_item, filters={"policy_id", "kind"}),
    res(Endorsement, "endorsements", "Avenants", "Polices",
        ["policy_id", "date", "description", "premium_delta", "invoice_number"], filters={"policy_id"}),
    res(Certificate, "certificates", "Attestations", "Polices",
        ["policy_id", "item_id", "number", "issued_on", "valid_until", "status", "status_reason"],
        workflow=certificate_flow, filters={"policy_id", "status"}),
    res(PremiumInstallment, "installments", "Échéancier de prime", "Primes",
        ["policy_id", "n", "due_on", "amount", "paid"], filters={"policy_id"}),
    res(PremiumPayment, "payments", "Encaissements", "Primes",
        ["policy_id", "date", "amount", "method", "reference"], filters={"policy_id"}),
    res(Remittance, "remittances", "Bordereaux", "Primes",
        ["number", "insurer_id", "period_end", "gross", "commission", "net", "status", "status_reason"],
        ["insurer_id", "period_end"], workflow=remittance_flow, validate=s.validate_remittance,
        filters={"insurer_id", "status"}),
    res(IntroducerCommission, "introducer-commissions", "Commissions des apporteurs", "Primes",
        ["introducer_id", "policy_id", "base", "amount", "paid_on", "status", "status_reason"],
        filters={"introducer_id", "status"}, actions={"pay": s.pay_introducer}, action_perms=("send_remittance",)),
    res(Quote, "quotes", "Demandes de cotation", "Clients et cotations",
        ["number", "client_id", "branch_id", "risk", "sum_insured", "start", "status", "status_reason"],
        ["client_id", "branch_id", "risk", "sum_insured", "start"], workflow=quote_flow,
        numbering={"setting": "numbering.quote_pattern", "name": "quote"}, filters={"status", "client_id"},
        actions={"compare": s.compare, "accept_offer": s.accept_offer}),
    res(Offer, "offers", "Offres", "Clients et cotations",
        ["quote_id", "insurer_id", "net_premium", "fees", "deductible", "terms", "chosen"],
        ["quote_id", "insurer_id", "net_premium", "fees", "deductible", "terms"], filters={"quote_id"}),
    res(Mandate, "mandates", "Mandats de courtage", "Clients et cotations",
        ["client_id", "signed_on", "expires_on", "exclusive", "reference", "status", "status_reason"],
        ["client_id", "signed_on", "expires_on", "exclusive", "reference"], workflow=mandate_flow,
        validate=s.validate_mandate, filters={"client_id", "status"}),
    res(Complaint, "complaints", "Réclamations", "Clients et cotations",
        ["client_id", "policy_id", "claim_id", "received_on", "subject", "details", "acknowledged_on", "answered_on",
         "answer", "status"], ["client_id", "policy_id", "claim_id", "received_on", "subject", "details", "answer"],
        workflow=complaint_flow, filters={"client_id", "status"}),
    res(Claim, "claims", "Sinistres", "Sinistres",
        ["number", *CW, "settled_amount", "received", "paid_to_client", "late_declaration", "status", "status_reason"],
        CW, workflow=claim_flow, validate=s.validate_claim, filters={"policy_id", "status"},
        actions={"receive_document": s.receive_document, "claim_payment": s.claim_payment}),
    res(ClaimDocument, "claim-documents", "Pièces des sinistres", "Sinistres",
        ["claim_id", "type_id", "received_on", "reference"], filters={"claim_id"}),
    res(ClaimPayment, "claim-payments", "Indemnités", "Sinistres",
        ["claim_id", "direction", "date", "amount", "reference"], filters={"claim_id", "direction"}),
    res(Insurer, "insurers", "Compagnies", "Paramétrage",
        ["contact_id", "code", "approval_number", "remittance_days", "is_active"],
        ["contact_id", "code", "approval_number", "remittance_days", "is_active"], filters={"is_active"}),
    res(CommissionRate, "commission-rates", "Conventions", "Paramétrage",
        ["insurer_id", "branch_id", "rate", "renewal_rate"], ["insurer_id", "branch_id", "rate", "renewal_rate"],
        filters={"insurer_id", "branch_id"}),
    res(Introducer, "introducers", "Apporteurs", "Paramétrage", ["contact_id", "code", "share", "is_active"],
        ["contact_id", "code", "share", "is_active"], filters={"is_active"}),
    res(Branch, "branches", "Branches", "Paramétrage", [*REF, "is_life", "tax_rate", "compulsory"],
        [*REF, "is_life", "tax_rate", "compulsory"], filters={"is_active"}),
    res(CoverageType, "coverages", "Garanties types", "Paramétrage", [*REF, "branch_id", "compulsory"],
        [*REF, "branch_id", "compulsory"], filters={"branch_id", "is_active"}),
    res(ClaimDocumentType, "claim-document-types", "Pièces types", "Paramétrage", [*REF, "branch_id", "required"],
        [*REF, "branch_id", "required"], filters={"branch_id", "is_active"}),
]
REGISTRY[M].sort(key=lambda r: [x.endpoint for x in R].index(r.endpoint))


@csrf_exempt
def report_view(request, code: str):
    """GET /insurance_brokerage/reports/<r01…r08>?entity=…"""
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

from . import dashboard  # noqa: E402,F401  (registers the indicators of /apps/insurance_brokerage)

# Work list kept in the menu although it belongs to a policy: the premiums to collect.
from omni.vertical import show_in_menu  # noqa: E402

show_in_menu(M, "installments")

# Side menu (docs/menu-lateral.md): the daily lists first.
from omni.vertical import side_menu  # noqa: E402

side_menu("insurance_brokerage", "policies", "claims", "installments", "quotes")
