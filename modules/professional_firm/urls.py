from omni.vertical import REGISTRY, VResource

from . import services as s
from .models import (ActivityCode, Bill, BillLine, BillPayment, ClientCheck, ConflictCheck, Court, Deadline,
                     Disbursement, EngagementLetter, ExpenseType, Matter, MatterDocument, MatterParty, MatterTeam,
                     Phase, PracticeArea, Rate, TimeEntry, TrustTransaction)
from .workflows import bill_flow, check_flow, letter_flow, matter_flow, time_flow

M = "professional_firm"
B = ["id", "entity_id"]
REF = ["code", "name", "order", "is_active"]
MW = ["client_id", "title", "area_id", "responsible_id", "fee_mode", "fixed_fee", "success_rate", "budget", "court",
      "court_ref_id", "case_reference", "engagement_signed_on", "project_ref"]
TW = ["matter_id", "user_id", "date", "minutes", "description", "billable", "activity_id", "phase_id"]
CW = ["client_id", "checked_on", "id_document", "beneficial_owners", "funds_origin", "pep", "risk"]


def res(model, slug, label, group, fields, writable=(), **kw):
    return VResource(model=model, endpoint=f"{M}/{slug}", module=M, label=label, group=group, fields=[*B, *fields],
                     writable=list(writable), **kw)


R = [
    res(Matter, "matters", "Dossiers", "Dossiers",
        ["number", *MW, "conflict_hits", "opened_on", "closed_on", "status", "status_reason"], MW, workflow=matter_flow,
        numbering={"setting": "numbering.matter_pattern", "name": "matter"},
        filters={"status", "client_id", "area_id", "responsible_id", "number"},
        actions={"check_conflicts": s.check_conflicts, "trust": s.post_trust, "transfer_trust": s.transfer_trust,
                 "report": s.report_action},
        action_perms=("trust_deposit", "trust_withdraw", "waive_conflict", "approve_kyc", "view_reports")),
    res(MatterParty, "parties", "Parties", "Dossiers", ["matter_id", "contact_id", "role"],
        ["matter_id", "contact_id", "role"], filters={"matter_id", "role", "contact_id"}),
    res(MatterTeam, "team", "Équipe", "Dossiers", ["matter_id", "user_id", "role"], ["matter_id", "user_id", "role"],
        filters={"matter_id", "user_id"}),
    res(Phase, "phases", "Phases", "Dossiers", ["matter_id", "name", "order", "budget", "done"],
        ["matter_id", "name", "order", "budget", "done"], filters={"matter_id"}),
    res(EngagementLetter, "letters", "Lettres de mission", "Dossiers",
        ["matter_id", "version", "scope", "fee_terms", "fee_mode", "signed_on", "document", "status", "status_reason"],
        ["matter_id", "scope", "fee_terms", "fee_mode", "document"], workflow=letter_flow, validate=s.validate_letter,
        filters={"matter_id", "status"}),
    res(ConflictCheck, "conflict-checks", "Contrôles de conflit", "Dossiers",
        ["matter_id", "hits", "waived_by_id", "waiver_reason", "created_at"], filters={"matter_id"}),
    res(MatterDocument, "documents", "Pièces du dossier", "Dossiers",
        ["matter_id", "title", "kind", "date", "reference", "confidential"],
        ["matter_id", "title", "kind", "date", "reference", "confidential"], filters={"matter_id", "kind"}),
    res(Deadline, "deadlines", "Délais", "Dossiers",
        ["matter_id", "kind", "title", "due", "owner_id", "done_on", "remind_days", "recurrence", "outcome"],
        ["matter_id", "kind", "title", "due", "owner_id", "remind_days", "recurrence"], validate=s.validate_deadline,
        filters={"matter_id", "owner_id", "kind"}, actions={"complete": s.complete_deadline}),
    res(ClientCheck, "client-checks", "Identification des clients", "Dossiers",
        [*CW, "valid_until", "approved_by_id", "status", "status_reason"], CW, workflow=check_flow,
        validate=s.validate_check, filters={"client_id", "status", "risk"}),
    res(TimeEntry, "time", "Temps passés", "Temps et frais",
        [*TW, "billed_minutes", "rate", "amount", "billed_amount", "approved_by_id", "bill_id", "status"], TW,
        workflow=time_flow, validate=s.validate_time, filters={"matter_id", "user_id", "status", "phase_id"}),
    res(Disbursement, "disbursements", "Débours", "Temps et frais",
        ["matter_id", "date", "label", "type_id", "amount", "taxable", "receipt", "bill_id"],
        ["matter_id", "date", "label", "type_id", "amount", "taxable", "receipt"], validate=s.validate_disbursement,
        filters={"matter_id"}),
    res(TrustTransaction, "trust", "Fonds clients", "Facturation",
        ["matter_id", "date", "kind", "amount", "reference", "balance_after"], filters={"matter_id", "kind"}),
    res(Bill, "bills", "Notes d'honoraires", "Facturation",
        ["number", "matter_id", "period_end", "fees", "disbursements_total", "success_fee", "discount",
         "trust_applied", "total", "paid", "invoice_number", "status", "status_reason"],
        ["matter_id", "period_end", "success_fee", "discount"], workflow=bill_flow, validate=s.validate_bill,
        numbering={"setting": "numbering.bill_pattern", "name": "bill"}, filters={"matter_id", "status"},
        actions={"prebill": s.prebill, "record_payment": s.record_payment}, action_perms=("issue_bill",)),
    res(BillLine, "bill-lines", "Lignes de pré-facture", "Facturation",
        ["bill_id", "kind", "time_id", "disbursement_id", "description", "value", "amount", "adjustment_reason"],
        ["amount", "adjustment_reason", "description"], validate=s.validate_line, filters={"bill_id", "kind"}),
    res(BillPayment, "bill-payments", "Encaissements", "Facturation",
        ["bill_id", "date", "amount", "method", "reference"], filters={"bill_id"}),
    res(PracticeArea, "areas", "Domaines", "Paramétrage", [*REF, "default_deadline_days"],
        [*REF, "default_deadline_days"], filters={"is_active"}),
    res(ActivityCode, "activities", "Codes d'activité", "Paramétrage", [*REF, "billable"], [*REF, "billable"],
        filters={"is_active"}),
    res(ExpenseType, "expense-types", "Types de débours", "Paramétrage", [*REF, "taxable"], [*REF, "taxable"],
        filters={"is_active"}),
    res(Court, "courts", "Juridictions", "Paramétrage", [*REF, "city"], [*REF, "city"], filters={"is_active"}),
    res(Rate, "rates", "Barème horaire", "Paramétrage", ["user_id", "grade", "area_id", "hourly", "valid_from"],
        ["user_id", "grade", "area_id", "hourly", "valid_from"], filters={"user_id", "area_id"}),
]
REGISTRY[M].sort(key=lambda r: [x.endpoint for x in R].index(r.endpoint))
urlpatterns = [u for r in R for u in r.urls()]

from . import dashboard  # noqa: E402,F401  (registers the indicators of /apps/professional_firm)

# Work lists kept in the menu although they belong to a parent record.
from omni.vertical import show_in_menu  # noqa: E402

show_in_menu(M, "deadlines")

# Side menu (docs/menu-lateral.md): the daily lists first.
from omni.vertical import side_menu  # noqa: E402

side_menu("professional_firm", "matters", "time", "bills", "deadlines")
