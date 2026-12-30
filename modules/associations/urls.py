from django.shortcuts import get_object_or_404
from django.urls import path
from rest_framework.decorators import api_view
from rest_framework.exceptions import ValidationError as BadRequest
from rest_framework.response import Response

from omni.core.permissions import accessible_entities, ensure_perm, has_perm
from omni.vertical import PARENT_GATES, VResource, side_menu

from . import addons
from . import services as s
from .models import (
    Activity,
    AidKind,
    Association,
    AssociationType,
    Candidacy,
    CashEntry,
    DuesCall,
    DuesLine,
    DuesScale,
    ElectedOfficial,
    Election,
    Investiture,
    LegalFiling,
    Mandate,
    Meeting,
    MeetingAttendance,
    Member,
    MemberCategory,
    MemberTransfer,
    Office,
    Organ,
    Payment,
    Remittance,
    Resolution,
    Section,
    SolidarityRequest,
    Statute,
    TontineLink,
)
from .workflows import (
    activity_flow,
    aid_flow,
    association_flow,
    call_flow,
    election_flow,
    filing_flow,
    investiture_flow,
    meeting_flow,
    member_flow,
    payment_flow,
    remittance_flow,
    statute_flow,
)

M = "associations"
R = []
B = ["id", "entity_id"]
REF = B + ["code", "name", "order", "is_active"]
REFW = ["code", "name", "order", "is_active"]
MEMBERS, GOV, MONEY, LIFE = "Adhérents", "Gouvernance", "Finances", "Vie associative"


def res(fields, writable, **kw):
    kw.setdefault("filters", set())
    R.append(VResource(module=M, fields=B + fields, writable=writable, **kw))
    return R[-1]


# Configuration
TYPE_F = ["needs_profession", "needs_area", "needs_origin", "needs_country", "companies_allowed", "is_party"]
res(REF[2:] + TYPE_F, REFW + TYPE_F, model=AssociationType, endpoint=f"{M}/types", label="Types d'associations",
    ordering="order")
CAT_F = ["votes", "pays_dues", "eligible"]
res(REF[2:] + CAT_F, REFW + CAT_F, model=MemberCategory, endpoint=f"{M}/categories", label="Catégories de membres",
    ordering="order")
res(REF[2:] + ["unique_holder", "term_months"], REFW + ["unique_holder", "term_months"], model=Office,
    endpoint=f"{M}/offices", label="Postes et fonctions", ordering="order")
res(REF[2:] + ["amount", "max_per_year"], REFW + ["amount", "max_per_year"], model=AidKind,
    endpoint=f"{M}/aid-kinds", label="Barème de solidarité", ordering="order")

# Gouvernance
ASSOC_W = ["code", "name", "acronym", "type_id", "legal_form", "purpose", "founded_on", "declared_on",
           "receipt_number", "authority", "headquarters", "contact_id", "currency"]
res(ASSOC_W + ["status", "status_reason"], ASSOC_W, model=Association, endpoint=f"{M}/associations",
    label="Associations", group=GOV, workflow=association_flow, validate=s.validate_association,
    filters={"code", "type_id", "legal_form"}, ordering="name",
    actions={"financial_report": s.financial_report, "membership_report": s.membership_report,
             "candidate_lists": s.lists_by_constituency})
res(["association_id", "kind", "version", "adopted_on", "meeting_id", "text", "status"],
    ["association_id", "kind", "version", "meeting_id", "text"], model=Statute, endpoint=f"{M}/statutes",
    label="Statuts et règlements", group=GOV, workflow=statute_flow)
SEC_W = ["association_id", "parent_id", "code", "name", "level", "country", "city", "currency", "remittance_rate",
         "is_active"]
res(SEC_W, SEC_W, model=Section, endpoint=f"{M}/sections", label="Sections et antennes", group=GOV,
    validate=s.validate_section, filters={"association_id", "level", "parent_id"}, ordering="code",
    actions={"compute_remittance": s.compute_remittance})
res(["association_id", "section_id", "kind", "name", "quorum_percent"],
    ["association_id", "section_id", "kind", "name", "quorum_percent"], model=Organ, endpoint=f"{M}/organs",
    label="Organes", group=GOV)
res(["organ_id", "office_id", "member_id", "start", "end", "election_id", "ended_on"],
    ["organ_id", "office_id", "member_id", "start", "end", "ended_on"], model=Mandate, endpoint=f"{M}/mandates",
    label="Bureau et mandats", group=GOV, filters={"organ_id", "member_id"},
    association_filter="organ__association_id", ordering="-start")
MEET_W = ["association_id", "organ_id", "kind", "title", "starts_at", "place", "agenda", "second_call", "minutes"]
res(MEET_W + ["convened_on", "voters", "represented", "quorum_met", "status", "status_reason"], MEET_W,
    model=Meeting, endpoint=f"{M}/meetings", label="Réunions et AG", group=GOV, workflow=meeting_flow,
    validate=s.validate_meeting, ordering="-starts_at", calendar="starts_at",
    actions={"attendance_sheet": s.attendance_sheet})
res(["meeting_id", "member_id", "proxy_id"], ["meeting_id", "member_id", "proxy_id"], model=MeetingAttendance,
    endpoint=f"{M}/attendance", label="Présences et procurations", validate=s.validate_attendance,
    association_filter="meeting__association_id")
RES_W = ["meeting_id", "order", "title", "text", "majority", "votes_for", "votes_against", "abstentions"]
res(RES_W + ["adopted"], RES_W, model=Resolution, endpoint=f"{M}/resolutions", label="Résolutions",
    validate=s.validate_resolution, association_filter="meeting__association_id", ordering="order")
res(["association_id", "organ_id", "meeting_id", "title", "date", "status", "status_reason"],
    ["association_id", "organ_id", "meeting_id", "title", "date"], model=Election, endpoint=f"{M}/elections",
    label="Élections internes", group=GOV, workflow=election_flow, ordering="-date")
res(["election_id", "office_id", "member_id", "votes", "elected"], ["election_id", "office_id", "member_id", "votes"],
    model=Candidacy, endpoint=f"{M}/candidacies", label="Candidatures", validate=s.validate_candidacy,
    association_filter="election__association_id")
res(["association_id", "kind", "authority", "due_on", "filed_on", "reference", "notes", "status"],
    ["association_id", "kind", "authority", "due_on", "reference", "notes"], model=LegalFiling,
    endpoint=f"{M}/filings", label="Formalités légales", group=GOV, workflow=filing_flow, ordering="due_on")

# Adhérents
MEMBER_W = ["association_id", "section_id", "contact_id", "category_id", "sponsor_id", "applied_on", "profession",
            "order_number", "specialty", "employer", "area", "block", "street", "origin_village", "origin_division",
            "country"]
res(["number"] + MEMBER_W + ["admitted_on", "card_valid_until", "status", "status_reason"], MEMBER_W, model=Member,
    endpoint=f"{M}/members", label="Adhérents", group=MEMBERS, workflow=member_flow, validate=s.validate_member,
    filters={"number", "association_id", "section_id", "category_id", "area", "origin_village"}, ordering="number",
    actions={"card": s.membership_card, "renew_card": s.renew_card, "transfer": s.transfer, "arrears": s.arrears},
    action_states={"card": ["active"], "renew_card": ["active"], "transfer": ["applicant", "active", "suspended"]})
res(["member_id", "from_section_id", "to_section_id", "date", "reason"], [], model=MemberTransfer,
    endpoint=f"{M}/transfers", label="Transferts de section", association_filter="member__association_id",
    ordering="-date")

# Finances
SCALE_W = ["association_id", "category_id", "section_id", "period", "amount", "currency", "valid_from"]
res(SCALE_W, SCALE_W, model=DuesScale, endpoint=f"{M}/scales", label="Barèmes de cotisation", group=MONEY,
    validate=s.validate_scale, ordering="-valid_from")
CALL_W = ["association_id", "section_id", "period", "label", "period_start", "due_date"]
res(CALL_W + ["expected", "collected", "status"], CALL_W, model=DuesCall, endpoint=f"{M}/calls",
    label="Appels de cotisation", group=MONEY, workflow=call_flow, ordering="-due_date")
res(["call_id", "member_id", "amount", "paid", "due_date", "status"], [], model=DuesLine, endpoint=f"{M}/dues",
    label="Cotisations dues", filters={"member_id", "call_id"}, association_filter="member__association_id",
    actions={"waive": s.waive_line},
    action_states={"waive": ["open"]}, extra={"balance": lambda o: str(o.balance)})
PAY_W = ["member_id", "payer", "line_id", "association_id", "section_id", "kind", "date", "amount", "currency",
         "method", "reference"]
res(["number"] + PAY_W + ["status", "status_reason"], PAY_W, model=Payment, endpoint=f"{M}/payments",
    label="Encaissements", group=MONEY, workflow=payment_flow, validate=s.validate_payment,
    filters={"number", "member_id", "kind", "method"}, ordering="-date")
CASH_W = ["association_id", "section_id", "date", "kind", "category", "label", "amount", "currency", "activity_id"]
res(CASH_W + ["payment_id"], CASH_W, model=CashEntry, endpoint=f"{M}/cash", label="Livre de caisse", group=MONEY,
    validate=s.validate_cash, filters={"section_id", "kind"}, ordering="-date")
res(["section_id", "parent_id", "period_start", "period_end", "base", "rate", "amount", "paid_on", "status"], [],
    model=Remittance, endpoint=f"{M}/remittances", label="Quotes-parts", group=MONEY, workflow=remittance_flow,
    association_filter="section__association_id", ordering="-period_end")
res(["association_id", "section_id", "tontine_ref", "label"], ["association_id", "section_id", "tontine_ref", "label"],
    model=TontineLink, endpoint=f"{M}/tontines", label="Tontines rattachées", validate=s.validate_tontine)

# Vie associative
ACT_W = ["association_id", "section_id", "kind", "title", "description", "place", "start", "end", "budget",
         "participants"]
res(ACT_W + ["spent", "status"], ACT_W, model=Activity, endpoint=f"{M}/activities", label="Activités et projets",
    group=LIFE, workflow=activity_flow, validate=s.validate_activity, ordering="-start", calendar="start")
AID_W = ["member_id", "kind_id", "event_date", "beneficiary", "description"]
res(["number"] + AID_W + ["amount_granted", "paid_on", "status", "status_reason"], AID_W, model=SolidarityRequest,
    endpoint=f"{M}/aids", label="Solidarité", group=LIFE, workflow=aid_flow, validate=s.validate_aid,
    filters={"number"}, association_filter="member__association_id", ordering="-event_date")
INV_W = ["association_id", "member_id", "ballot", "year", "constituency", "list_position", "running_mate",
         "primary_votes"]
res(INV_W + ["status", "status_reason"], INV_W, model=Investiture, endpoint=f"{M}/investitures",
    label="Investitures (partis)", group=LIFE, workflow=investiture_flow, validate=s.validate_investiture,
    filters={"ballot", "year"}, ordering="-year")
res(["member_id", "investiture_id", "office", "body", "start", "end"],
    ["member_id", "investiture_id", "office", "body", "start", "end"], model=ElectedOfficial,
    endpoint=f"{M}/elected", label="Élus", group=LIFE, association_filter="member__association_id",
    ordering="-start")

PARENT_GATES[M] = addons.AddonGate()


@api_view(["GET", "POST"])
def association_addons(request, pk: int):
    """Add-ons of one association. POST {"addon": name, "enabled": bool} switches one on or off."""
    association = get_object_or_404(
        Association.objects.select_related("type").filter(entity__in=accessible_entities(request.user)), pk=pk)
    ensure_perm(request.user, f"{M}.view_association", entity_id=association.entity_id)
    if request.method == "POST":
        name, enabled = request.data.get("addon"), request.data.get("enabled")
        if not isinstance(name, str) or not isinstance(enabled, bool):
            raise BadRequest({"addon": ["Expected {addon: name, enabled: true or false}."]})
        association = addons.set_addon(association, name, enabled, actor=request.user)
    return Response({
        "association": {"id": association.pk, "name": association.name, "entity_id": association.entity_id},
        "can_manage": has_perm(request.user, f"{M}.change_association", entity_id=association.entity_id),
        "addons": addons.describe(association),
    })


# Before the resources: `<pk>/<action>` would take « addons » for a transition.
urlpatterns = [path(f"{M}/associations/<int:pk>/addons", association_addons)]
urlpatterns += [u for r in R for u in r.urls()]

from . import dashboard  # noqa: E402,F401

side_menu(M, "members", "payments", "meetings", "aids", create="members",
          counts={"members": "status=applicant", "aids": "status=submitted"})
