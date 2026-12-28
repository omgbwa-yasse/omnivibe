"""API and generic screens of module 142 (/apps/crm), plus the public capture endpoint, the pipeline board and
the reports (funnel R01, forecast R02)."""

import functools
import json

from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.core.permissions import accessible_entities, ensure_perm, has_perm
from omni.vertical import REGISTRY, VResource

from . import services as s
from .models import (
    AccountDomain,
    Activity,
    ActivityType,
    CaptureForm,
    DuplicateCandidate,
    Enrollment,
    FormSubmission,
    Lead,
    LeadSource,
    LostReason,
    Opportunity,
    OpportunityLine,
    Pipeline,
    SalesTarget,
    SalesTeam,
    ScoringRule,
    Sequence,
    SequenceStep,
    Stage,
    StageChange,
    TeamMember,
    Territory,
)
from .workflows import activity_flow, enrollment_flow, lead_flow, opportunity_flow

M = "crm"
BASE = ["id", "entity_id"]
REF = ["code", "name", "order", "is_active"]
R = []


def guard(perm: str, fn):
    """Custom actions check their right like transitions do (the kit only checks transitions)."""

    @functools.wraps(fn)
    def run(obj, actor, data):
        ensure_perm(actor, f"{M}.{perm}", entity_id=obj.entity_id)
        return fn(obj, actor, data)

    return run


def res(model, slug, label, group, fields, writable=(), **kw):
    R.append(VResource(model=model, endpoint=f"{M}/{slug}", module=M, label=label, group=group,
                       fields=[*BASE, *fields], writable=list(writable), **kw))


def _lead_before(obj, created):
    s.prepare_lead(obj, created)


def _opp_before(obj, created):
    s.prepare_opportunity(obj, created)


SALES, LEADS, ACTS, REFS, ORG = "Pipeline", "Pistes", "Activités", "Référentiels", "Équipes commerciales"

# Leads
res(Lead, "leads", "Pistes", LEADS,
    ["number", "title", "contact_name", "job_title", "company_name", "email", "phone", "website", "city", "country",
     "source_id", "campaign_ref", "expected_revenue", "currency", "description", "team_id", "owner_id", "score",
     "rating", "duplicate_of_id", "contact_id", "account_id", "opportunity_id", "consent", "last_activity_at",
     "status", "status_reason"],
    ["title", "contact_name", "job_title", "company_name", "email", "phone", "website", "city", "country",
     "source_id", "campaign_ref", "expected_revenue", "currency", "description", "team_id", "owner_id", "consent"],
    workflow=lead_flow, validate=s.validate_lead, before_save=_lead_before, ordering="-created_at",
    numbering={"setting": "numbering.lead_pattern", "name": "lead"},
    filters={"status", "rating", "owner_id", "team_id", "source_id", "number", "email", "campaign_ref"},
    actions={"merge": guard("merge_lead", s.merge_leads), "rescore": guard("change_lead", s.rescore),
             "reassign": guard("assign_lead", s.reassign), "enroll": guard("change_lead", s.enroll)},
    action_perms=("merge_lead", "assign_lead"), icon="user-plus", short="Pistes")
res(DuplicateCandidate, "duplicates", "Doublons à vérifier", LEADS, ["lead_id", "other_id", "reason", "status"], [],
    filters={"status", "lead_id"},
    actions={"merge_pair": guard("merge_lead", s.merge_candidate),
             "dismiss": guard("merge_lead", s.dismiss_candidate)})
res(FormSubmission, "submissions", "Envois des formulaires", LEADS,
    ["form_id", "data", "origin", "ip_address", "lead_id", "rejected", "created_at"], [],
    ordering="-created_at", filters={"form_id", "rejected"})

# Opportunities
res(Opportunity, "opportunities", "Opportunités", SALES,
    ["number", "name", "account_id", "contact_id", "pipeline_id", "stage_id", "amount", "currency", "probability",
     "weighted_amount", "expected_close", "team_id", "owner_id", "lead_id", "source_id", "campaign_ref", "priority",
     "description", "stage_changed_at", "next_activity_on", "is_stalled", "lost_reason_id", "competitor",
     "quote_id", "closed_on", "status", "status_reason"],
    ["name", "account_id", "contact_id", "pipeline_id", "stage_id", "amount", "currency", "expected_close",
     "team_id", "owner_id", "source_id", "campaign_ref", "priority", "description", "competitor"],
    workflow=opportunity_flow, validate=s.validate_opportunity, before_save=_opp_before, ordering="-created_at",
    numbering={"setting": "numbering.opportunity_pattern", "name": "opportunity"},
    filters={"status", "pipeline_id", "stage_id", "owner_id", "team_id", "is_stalled", "account_id", "number",
             "expected_close", "campaign_ref"},
    actions={"move_stage": guard("change_opportunity", s.move_stage),
             "make_quote": guard("quote_opportunity", s.make_quote),
             "enroll": guard("change_opportunity", s.enroll)},
    action_perms=("quote_opportunity",), icon="target", short="Opportunités")
res(OpportunityLine, "opportunity-lines", "Produits de l'opportunité", SALES,
    ["opportunity_id", "product_id", "label", "quantity", "unit_price", "discount_percent", "tax_rate", "subtotal"],
    ["opportunity_id", "product_id", "label", "quantity", "unit_price", "discount_percent", "tax_rate"],
    before_save=s.prepare_line, filters={"opportunity_id"})
res(StageChange, "stage-changes", "Historique des étapes", SALES,
    ["opportunity_id", "from_stage_id", "to_stage_id", "days_in_stage", "amount", "created_at"], [],
    ordering="-created_at", filters={"opportunity_id", "to_stage_id"})
res(SalesTarget, "targets", "Objectifs commerciaux", SALES,
    ["user_id", "team_id", "year", "month", "amount", "achieved"], ["user_id", "team_id", "year", "month", "amount"],
    ordering="-year", filters={"year", "month", "user_id", "team_id"})

# Activities and sequences
res(Activity, "activities", "Activités", ACTS,
    ["type_id", "subject", "due_on", "due_time", "duration_minutes", "owner_id", "lead_id", "opportunity_id",
     "contact_id", "note", "outcome", "enrollment_id", "done_at", "status", "status_reason"],
    ["type_id", "subject", "due_on", "due_time", "duration_minutes", "owner_id", "lead_id", "opportunity_id",
     "contact_id", "note"],
    workflow=activity_flow, validate=s.validate_activity, ordering="due_on",
    filters={"status", "owner_id", "lead_id", "opportunity_id", "contact_id", "type_id", "due_on"},
    icon="calendar-check", short="Activités")
res(Sequence, "sequences", "Séquences de relance", ACTS, [*REF, "stop_on_reply"], [*REF, "stop_on_reply"],
    filters={"is_active"})
res(SequenceStep, "sequence-steps", "Étapes des séquences", ACTS,
    ["sequence_id", "position", "delay_days", "activity_type_id", "subject", "template"],
    ["sequence_id", "position", "delay_days", "activity_type_id", "subject", "template"], ordering="position",
    filters={"sequence_id"})
res(Enrollment, "enrollments", "Inscriptions aux séquences", ACTS,
    ["sequence_id", "lead_id", "opportunity_id", "current_step", "next_due_on", "status", "status_reason"], [],
    workflow=enrollment_flow, filters={"status", "sequence_id", "lead_id", "opportunity_id"})

# Sales organisation
res(SalesTeam, "teams", "Équipes commerciales", ORG, [*REF, "leader_id", "territory_id", "assignment"],
    [*REF, "leader_id", "territory_id", "assignment"], filters={"is_active"})
res(TeamMember, "team-members", "Membres des équipes", ORG,
    ["team_id", "user_id", "weight", "max_open_leads", "is_active"],
    ["team_id", "user_id", "weight", "max_open_leads", "is_active"], filters={"team_id", "user_id", "is_active"})
res(Territory, "territories", "Territoires", ORG, [*REF, "countries", "cities"], [*REF, "countries", "cities"],
    filters={"is_active"})
res(AccountDomain, "account-domains", "Domaines des comptes", ORG, ["account_id", "domain"], ["account_id", "domain"],
    filters={"account_id", "domain"})

# References
res(Pipeline, "pipelines", "Pipelines", REFS, [*REF, "is_default", "team_id", "rotting_days"],
    [*REF, "is_default", "team_id", "rotting_days"], validate=s.validate_pipeline, filters={"is_active"})
res(Stage, "stages", "Étapes", REFS, [*REF, "pipeline_id", "kind", "probability", "rotting_days", "checklist"],
    [*REF, "pipeline_id", "kind", "probability", "rotting_days", "checklist"], validate=s.validate_stage,
    ordering="order", filters={"pipeline_id", "kind", "is_active"})
res(LeadSource, "sources", "Origines des pistes", REFS, REF, REF, filters={"is_active"})
res(LostReason, "lost-reasons", "Motifs de perte", REFS, REF, REF, filters={"is_active"})
res(ActivityType, "activity-types", "Types d'activité", REFS, [*REF, "default_days", "icon"],
    [*REF, "default_days", "icon"], filters={"is_active"})
res(ScoringRule, "scoring-rules", "Règles de notation", REFS, [*REF, "field", "operator", "value", "points"],
    [*REF, "field", "operator", "value", "points"], filters={"is_active", "field"})
res(CaptureForm, "forms", "Formulaires de capture", REFS,
    [*REF, "token", "fields_spec", "source_id", "team_id", "campaign_ref", "thanks_message", "allowed_origins",
     "ask_consent", "submissions"],
    [*REF, "fields_spec", "source_id", "team_id", "campaign_ref", "thanks_message", "allowed_origins",
     "ask_consent"],
    filters={"is_active"}, actions={"embed_code": guard("view_captureform", s.embed_code)})


# ── Non-CRUD views ────────────────────────────────────────────────────────────────────────────


def _entity(request):
    from omni.api import _auth

    if denied := _auth(request):
        return None, denied
    try:
        eid = int(request.GET.get("entity") or request.headers.get("X-Omni-Entity") or 0)
    except ValueError:
        eid = 0
    ids = list(accessible_entities(request.user).values_list("id", flat=True))
    eid = eid if eid in ids else (ids[0] if ids else 0)
    if not eid or not has_perm(request.user, f"{M}.view_opportunity", entity_id=eid):
        return None, JsonResponse({"message": "Forbidden"}, status=403)
    return eid, None


def board_view(request):
    """Pipeline board (kanban by stage, F07): stages of a pipeline with their open opportunities."""
    eid, denied = _entity(request)
    if denied:
        return denied
    pipelines = list(Pipeline.objects.filter(entity_id=eid, is_active=True, archived_at__isnull=True)
                     .order_by("order", "id").values("id", "name", "is_default"))
    pid = request.GET.get("pipeline")
    pipeline = (Pipeline.objects.filter(entity_id=eid, pk=pid).first() if pid and pid.isdigit()
                else s.default_pipeline(eid))
    if pipeline is None:
        return JsonResponse({"pipelines": pipelines, "pipeline": None, "stages": []})
    opps = (Opportunity.objects.filter(entity_id=eid, pipeline=pipeline, status="open", archived_at__isnull=True)
            .select_related("account", "contact", "owner").order_by("-priority", "expected_close"))
    if owner := request.GET.get("owner"):
        opps = opps.filter(owner_id=owner)
    cards: dict[int, list] = {}
    for o in opps[:500]:
        cards.setdefault(o.stage_id, []).append({
            "id": o.id, "number": o.number, "name": o.name, "amount": str(o.amount), "currency": o.currency,
            "weighted": str(o.weighted_amount), "probability": str(o.probability),
            "account": o.account.name if o.account_id else (o.contact.name if o.contact_id else ""),
            "owner": (o.owner.get_full_name() or o.owner.get_username()) if o.owner_id else "",
            "expected_close": o.expected_close.isoformat() if o.expected_close else None,
            "next_activity_on": o.next_activity_on.isoformat() if o.next_activity_on else None,
            "stalled": o.is_stalled, "priority": o.priority})
    stages = []
    for st in pipeline.stages.filter(is_active=True, kind="open").order_by("order", "id"):
        rows = cards.get(st.id, [])
        stages.append({"id": st.id, "name": st.name, "probability": str(st.probability), "cards": rows,
                       "count": len(rows), "amount": str(sum((float(c["amount"]) for c in rows), 0.0))})
    return JsonResponse({"pipelines": pipelines, "pipeline": {"id": pipeline.id, "name": pipeline.name},
                         "stages": stages,
                         "can_move": has_perm(request.user, f"{M}.change_opportunity", entity_id=eid),
                         "can_close": has_perm(request.user, f"{M}.close_opportunity", entity_id=eid),
                         "lost_reasons": list(LostReason.objects.filter(entity_id=eid, is_active=True)
                                              .values("id", "name"))})


def reports_view(request, name: str):
    """R01 funnel, R02 forecast."""
    eid, denied = _entity(request)
    if denied:
        return denied
    if name == "funnel":
        pid = request.GET.get("pipeline")
        data = s.funnel(eid, int(pid) if pid and pid.isdigit() else None)
    elif name == "forecast":
        data = s.forecast(eid, min(24, int(request.GET.get("months") or 6)))
    else:
        return JsonResponse({"message": "Unknown report"}, status=404)
    return JsonResponse({"data": data}, json_dumps_params={"default": str})


def capture_view(request, token: str):
    """Public endpoint of the capture forms (F16, RG19): no account needed; JSON or form-encoded."""
    if request.method == "OPTIONS":
        response = JsonResponse({})
    elif request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    else:
        if (request.content_type or "").startswith("application/json"):
            try:
                data = json.loads(request.body or b"{}")
            except ValueError:
                return JsonResponse({"message": "Invalid JSON"}, status=400)
        else:
            data = request.POST.dict()
        origin = request.headers.get("Origin") or request.headers.get("Referer") or ""
        ip = (request.headers.get("X-Forwarded-For") or request.META.get("REMOTE_ADDR") or "").split(",")[0].strip()
        try:
            sub = s.submit_form(token=token, data=data if isinstance(data, dict) else {}, origin=origin,
                                ip=ip or None)
        except ObjectDoesNotExist:
            return JsonResponse({"message": "Unknown form"}, status=404)
        except ValidationError as e:
            return JsonResponse({"message": "Invalid", "errors": e.message_dict}, status=400)
        if sub.rejected and sub.rejected != "honeypot":
            return JsonResponse({"message": sub.rejected}, status=429 if sub.rejected == "rate_limit" else 400)
        form = CaptureForm.objects.get(token=token)
        response = JsonResponse({"ok": True, "message": form.thanks_message or "Merci, nous revenons vers vous."})
    response["Access-Control-Allow-Origin"] = request.headers.get("Origin") or "*"
    response["Access-Control-Allow-Methods"] = "POST, OPTIONS"
    response["Access-Control-Allow-Headers"] = "Content-Type"
    return response


urlpatterns = [
    path(f"{M}/board", csrf_exempt(board_view)),
    path(f"{M}/reports/<slug:name>", csrf_exempt(reports_view)),
    path(f"{M}/capture/<str:token>", csrf_exempt(capture_view)),
    *[u for r in R for u in r.urls()],
]

from . import dashboard  # noqa: E402,F401  (registers the indicators of /apps/crm)

assert [r.endpoint for r in REGISTRY[M]] == [r.endpoint for r in R]

# Work lists kept in the menu although they belong to a parent record.
from omni.vertical import show_in_menu  # noqa: E402

show_in_menu(M, "duplicates")

# Side menu (docs/menu-lateral.md): the daily lists first, then « New lead ».
from omni.vertical import side_menu  # noqa: E402

side_menu(M, "leads", "opportunities", "activities", create="leads",
          counts={"leads": "status=new", "activities": "status=planned"})
