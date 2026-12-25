"""Rules of module 142 CRM (RG01–RG24, docs/02-fonctionnalites.md §2.4).

Workflows call the guards and effects; API actions call the public functions `fn(obj, actor, data)`.
Interfaces for other modules (docs/03 §3.8): `create_lead(...)` (24 Marketing, 73 Communication, forms) and
`submit_form(...)` (public capture endpoint)."""

from __future__ import annotations

import datetime as dt
import re
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Count, Q, Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting
from omni.vertical import BusinessRuleError, assign_number, emit, payload, require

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
    Stage,
    StageChange,
    TeamMember,
)

M = "crm"
HUNDRED = Decimal("100")
OPEN_LEAD = ("new", "contacted", "qualified")


def _p(key: str, entity_id: int):
    return get_setting(M, key, entity=entity_id)


def _d(value) -> Decimal:
    return Decimal(str(value or 0))


def _today() -> dt.date:
    return timezone.localdate()


def _id(data: dict, key: str):
    value = data.get(key)
    return int(value) if value not in (None, "") else None


# ── RG08 Accounts by email domain ─────────────────────────────────────────────────────────────


def email_domain(email: str) -> str:
    return email.rsplit("@", 1)[1].strip().lower() if email and "@" in email else ""


def public_domains(entity_id: int) -> set[str]:
    return {d.strip().lower() for d in str(_p("accounts.public_domains", entity_id) or "").split(",") if d.strip()}


def account_for_email(entity_id: int, email: str):
    """RG08 — The account (company contact) owning the email's domain; never for a public webmail domain."""
    from modules.contacts.models import Contact

    domain = email_domain(email)
    if not domain or domain in public_domains(entity_id) or not _p("accounts.link_by_domain", entity_id):
        return None
    known = AccountDomain.objects.filter(entity_id=entity_id, domain=domain).select_related("account").first()
    if known and known.account.archived_at is None:
        return known.account
    return (Contact.objects.filter(entity_id=entity_id, kind="company", archived_at__isnull=True,
                                   email__iendswith=f"@{domain}").order_by("id").first())


def remember_domain(account, email: str) -> None:
    domain = email_domain(email)
    if account and domain and domain not in public_domains(account.entity_id):
        AccountDomain.objects.get_or_create(entity_id=account.entity_id, domain=domain,
                                            defaults={"account": account})


# ── RG03 Score ────────────────────────────────────────────────────────────────────────────────


def _lead_value(lead: Lead, field: str):
    if field == "source":
        return lead.source.code if lead.source_id else ""
    if field == "activities":
        return Activity.objects.filter(lead_id=lead.pk, status="done").count() if lead.pk else 0
    return getattr(lead, field, "")


def _matches(rule: ScoringRule, value) -> bool:
    if rule.operator == "filled":
        return value not in ("", None, 0, Decimal("0"))
    if rule.operator == "gte":
        try:
            return _d(value) >= _d(rule.value)
        except Exception:                                         # noqa: BLE001 — not a number
            return False
    text, wanted = str(value or "").lower(), (rule.value or "").lower()
    return text == wanted if rule.operator == "equals" else bool(wanted) and wanted in text


def score_lead(lead: Lead) -> int:
    """RG03 — Sum of the matching active rules, kept between 0 and 100; rating from P04/P05."""
    rules = ScoringRule.objects.filter(entity_id=lead.entity_id, is_active=True, archived_at__isnull=True)
    score = max(0, min(100, sum(r.points for r in rules if _matches(r, _lead_value(lead, r.field)))))
    lead.score = score
    hot, warm = int(_p("scoring.hot_threshold", lead.entity_id)), int(_p("scoring.warm_threshold", lead.entity_id))
    lead.rating = "hot" if score >= hot else "warm" if score >= warm else "cold"
    return score


# ── RG05 Duplicates ───────────────────────────────────────────────────────────────────────────


def _digits(value: str) -> str:
    return re.sub(r"\D", "", value or "")


def find_duplicate(lead: Lead) -> tuple[Lead | None, str]:
    """RG05 — An open lead of the entity with the same email, the same phone or the same name and company."""
    qs = Lead.objects.filter(entity_id=lead.entity_id, archived_at__isnull=True, status__in=OPEN_LEAD)
    if lead.pk:
        qs = qs.exclude(pk=lead.pk)
    if lead.email and (hit := qs.filter(email__iexact=lead.email).first()):
        return hit, "email"
    digits = _digits(lead.phone)
    if len(digits) >= 6:
        for other in qs.exclude(phone="").only("id", "phone"):
            if _digits(other.phone).endswith(digits[-9:]):
                return other, "phone"
    if lead.contact_name and lead.company_name and (hit := qs.filter(
            contact_name__iexact=lead.contact_name.strip(), company_name__iexact=lead.company_name.strip()).first()):
        return hit, "name"
    return None, ""


# ── RG04 Assignment ───────────────────────────────────────────────────────────────────────────


def team_for(lead: Lead) -> SalesTeam | None:
    """RG04 — The lead's team, else the team whose territory matches its city or country, else the default team."""
    if lead.team_id:
        return lead.team
    teams = SalesTeam.objects.filter(entity_id=lead.entity_id, is_active=True, archived_at__isnull=True)
    country, city = (lead.country or "").upper(), (lead.city or "").strip().lower()
    for team in teams.select_related("territory").exclude(territory=None):
        t = team.territory
        if city and city in {c.lower() for c in t.cities}:
            return team
    for team in teams.select_related("territory").exclude(territory=None):
        if country and country in {c.upper() for c in team.territory.countries}:
            return team
    code = _p("assignment.default_team", lead.entity_id)
    return teams.filter(code=code).first() if code else teams.order_by("order", "id").first()


def next_salesperson(team: SalesTeam):
    """RG04 — Round robin (each member in turn) or weighted round robin (a member appears `weight` times);
    members at their open-lead limit are skipped."""
    members = list(TeamMember.objects.filter(team=team, is_active=True).select_related("user").order_by("user_id"))
    eligible = []
    for m in members:
        if m.max_open_leads:
            load = Lead.objects.filter(entity_id=team.entity_id, owner=m.user, status__in=OPEN_LEAD,
                                       archived_at__isnull=True).count()
            if load >= m.max_open_leads:
                continue
        eligible += [m.user] * (max(1, m.weight) if team.assignment == "weighted" else 1)
    if not eligible:
        return None
    ids = [u.id for u in eligible]
    if team.last_assigned_id in ids:
        last = len(ids) - 1 - ids[::-1].index(team.last_assigned_id)
        return eligible[(last + 1) % len(eligible)]
    return eligible[0]


def assign(lead: Lead) -> None:
    if not _p("assignment.auto", lead.entity_id) or lead.owner_id:
        if not lead.team_id:
            lead.team = team_for(lead)
        return
    team = team_for(lead)
    lead.team = team
    if team and team.assignment != "manual" and (user := next_salesperson(team)):
        lead.owner = user
        SalesTeam.objects.filter(pk=team.pk).update(last_assigned=user)


# ── Leads (F01–F05) ───────────────────────────────────────────────────────────────────────────


def validate_lead(lead: Lead) -> None:
    """RG01–RG02 — A way to reach the prospect; normalized country and email."""
    require(bool(lead.email or lead.phone), "RG02", _("Give an email or a phone number."), "email")
    lead.country = (lead.country or "").upper()
    lead.email = (lead.email or "").strip().lower()
    if not lead.currency:
        lead.currency = "XAF"


def prepare_lead(lead: Lead, created: bool) -> None:
    """Before save: account by domain (RG08), score (RG03), duplicate (RG05), assignment on creation (RG04)."""
    if lead.email and not lead.account_id:
        lead.account = account_for_email(lead.entity_id, lead.email)
    score_lead(lead)
    other, _reason = find_duplicate(lead)
    lead.duplicate_of = other
    if created:
        assign(lead)


def after_lead_saved(lead: Lead, created: bool) -> None:
    if lead.duplicate_of_id:
        _reason = find_duplicate(lead)[1] or "email"
        DuplicateCandidate.objects.get_or_create(entity_id=lead.entity_id, lead=lead, other_id=lead.duplicate_of_id,
                                                 defaults={"reason": _reason})
    if created:
        emit("crm.lead.created", payload(lead, None, owner_id=lead.owner_id, score=lead.score))


@transaction.atomic
def create_lead(*, entity_id: int, title: str, actor=None, source_code: str = "", **fields) -> Lead:
    """Interface — Create a lead from another module (marketing, communication) or a capture form."""
    lead = Lead(entity_id=entity_id, title=(title or "").strip()[:200] or _("New lead"), created_by=actor, **fields)
    if source_code and not lead.source_id:
        lead.source = LeadSource.objects.filter(entity_id=entity_id, code=source_code).first()
    validate_lead(lead)
    prepare_lead(lead, True)
    assign_number(lead, module=M, setting="numbering.lead_pattern", name="lead")
    lead.save()                      # handlers.after_lead_saved: duplicate pair, crm.lead.created
    return lead


def guard_convert(lead: Lead, actor, data) -> None:
    if lead.status != "qualified":
        require(bool(_p("leads.convert_unqualified", lead.entity_id)), "RG06",
                _("Qualify the lead before converting it."))
    require(not lead.duplicate_of_id or bool(data.get("ignore_duplicate")), "RG05",
            _("This lead looks like another one: merge them or confirm with ignore_duplicate."))


def effect_convert(lead: Lead, actor, data) -> None:
    """RG07 — Conversion: the account (company) and the contact (person) are found or created in module 9,
    then an opportunity is opened at the first stage of the chosen (or default) pipeline."""
    from modules.contacts.models import Contact
    from modules.contacts.selectors import find_duplicates

    account = lead.account
    if not account and lead.company_name:
        account = Contact.objects.filter(entity_id=lead.entity_id, kind="company", archived_at__isnull=True,
                                         name__iexact=lead.company_name.strip()).first()
        if account is None:
            account = Contact(entity_id=lead.entity_id, kind="company", name=lead.company_name.strip(),
                              city=lead.city, country=lead.country, created_by=actor)
            account.refresh_search_keys()
            account.save()
    remember_domain(account, lead.email)
    person = lead.contact
    if not person and (lead.contact_name or lead.email):
        found = [c for c in find_duplicates(entity_id=lead.entity_id, name=lead.contact_name, email=lead.email,
                                            phone=lead.phone) if c.kind == "person"]
        person = found[0] if found else Contact(
            entity_id=lead.entity_id, kind="person", name=(lead.contact_name or lead.email).strip(),
            email=lead.email, phone=lead.phone, job_title=lead.job_title, city=lead.city, country=lead.country,
            company=account, created_by=actor)
        if person._state.adding:
            person.refresh_search_keys()
            person.save()
    lead.contact, lead.account = person, account
    lead.converted_at = timezone.now()
    if data.get("create_opportunity", True) in (False, "false", "0", 0):
        return
    pipeline = (Pipeline.objects.filter(entity_id=lead.entity_id, pk=_id(data, "pipeline_id")).first()
                or default_pipeline(lead.entity_id))
    require(pipeline is not None, "RG09", _("Create a pipeline first."))
    opp = Opportunity(entity_id=lead.entity_id, name=lead.title, account=account, contact=person, pipeline=pipeline,
                      stage=first_stage(pipeline), amount=lead.expected_revenue, currency=lead.currency,
                      team=lead.team, owner=lead.owner or actor, lead=lead, source=lead.source,
                      campaign_ref=lead.campaign_ref, description=lead.description, created_by=actor)
    prepare_opportunity(opp, True)
    assign_number(opp, module=M, setting="numbering.opportunity_pattern", name="opportunity")
    opp.save()
    StageChange.objects.create(entity_id=opp.entity_id, opportunity=opp, to_stage=opp.stage, amount=opp.amount,
                               created_by=actor)
    Activity.objects.filter(lead=lead, status="planned").update(opportunity=opp)
    lead.opportunity = opp
    emit("crm.opportunity.created", payload(opp, actor, lead_id=lead.pk))


@transaction.atomic
def merge_leads(lead: Lead, actor, data) -> Lead:
    """RG06 — Merge `other_id` into this lead: empty fields filled, activities moved, the other archived."""
    other = Lead.objects.select_for_update().get(pk=_id(data, "other_id"), entity_id=lead.entity_id)
    require(other.pk != lead.pk, "RG06", _("Choose another lead."))
    require(other.status in OPEN_LEAD and lead.status in OPEN_LEAD, "RG06", _("Only open leads can be merged."))
    fields = ["contact_name", "job_title", "company_name", "email", "phone", "website", "city", "country",
              "source_id", "campaign_ref", "description", "owner_id", "team_id", "account_id", "contact_id"]
    for f in fields:
        if getattr(lead, f) in ("", None) and getattr(other, f) not in ("", None):
            setattr(lead, f, getattr(other, f))
    lead.expected_revenue = max(lead.expected_revenue, other.expected_revenue)
    lead.consent = lead.consent or other.consent
    Activity.objects.filter(lead=other).update(lead=lead)
    DuplicateCandidate.objects.filter(Q(lead=other) | Q(other=other) | Q(lead=lead, other=other)).update(
        status="merged")
    other.status, other.status_reason, other.archived_at = "disqualified", _("Merged into %s") % lead, timezone.now()
    other.save(update_fields=["status", "status_reason", "archived_at", "updated_at"])
    lead.duplicate_of = None
    score_lead(lead)
    lead.save()
    emit("crm.lead.merged", payload(lead, actor, absorbed_id=other.pk))
    return lead


def merge_candidate(candidate: DuplicateCandidate, actor, data) -> Lead:
    ensure_perm(actor, f"{M}.change_lead", entity_id=candidate.entity_id)
    require(candidate.status == "open", "RG06", _("This pair was already handled."))
    keep = candidate.other if data.get("keep") == "other" else candidate.lead
    gone = candidate.lead if keep.pk == candidate.other_id else candidate.other
    return merge_leads(keep, actor, {"other_id": gone.pk})


def dismiss_candidate(candidate: DuplicateCandidate, actor, data) -> DuplicateCandidate:
    require(candidate.status == "open", "RG06", _("This pair was already handled."))
    candidate.status = "dismissed"
    candidate.save(update_fields=["status", "updated_at"])
    Lead.objects.filter(pk=candidate.lead_id, duplicate_of_id=candidate.other_id).update(duplicate_of=None)
    return candidate


def rescore(lead: Lead, actor, data) -> Lead:
    score_lead(lead)
    lead.save(update_fields=["score", "rating", "updated_at"])
    return lead


def reassign(lead: Lead, actor, data) -> Lead:
    """F04 — Give the lead to another salesperson (owner_id) or run the automatic assignment again."""
    require(lead.status in OPEN_LEAD, "RG04", _("Only an open lead can be reassigned."))
    if uid := _id(data, "owner_id"):
        lead.owner = get_user_model().objects.get(pk=uid)
    else:
        lead.owner = None
        lead.team = None
        lead.save(update_fields=["owner", "team"])
        assign(lead)
    lead.save()
    emit("crm.lead.assigned", payload(lead, actor, owner_id=lead.owner_id))
    return lead


# ── Pipelines and opportunities (F06–F12) ─────────────────────────────────────────────────────


def default_pipeline(entity_id: int) -> Pipeline | None:
    qs = Pipeline.objects.filter(entity_id=entity_id, is_active=True, archived_at__isnull=True)
    return qs.filter(is_default=True).first() or qs.order_by("order", "id").first()


def first_stage(pipeline: Pipeline) -> Stage:
    stage = pipeline.stages.filter(kind="open", is_active=True).order_by("order", "id").first()
    require(stage is not None, "RG09", _("The pipeline has no open stage."))
    return stage


def closing_stage(pipeline: Pipeline, kind: str) -> Stage | None:
    return pipeline.stages.filter(kind=kind, is_active=True).order_by("order", "id").first()


def validate_stage(stage: Stage) -> None:
    require(Decimal("0") <= stage.probability <= HUNDRED, "RG09", _("Probability is between 0 and 100."),
            "probability")
    if stage.kind == "won":
        stage.probability = HUNDRED
    elif stage.kind == "lost":
        stage.probability = Decimal("0")


def validate_pipeline(pipeline: Pipeline) -> None:
    if pipeline.is_default:
        Pipeline.objects.filter(entity_id=pipeline.entity_id, is_default=True).exclude(pk=pipeline.pk).update(
            is_default=False)


def validate_opportunity(opp: Opportunity) -> None:
    """RG09 — The stage belongs to the pipeline and is an open stage while the opportunity is open."""
    if not opp.pipeline_id:
        opp.pipeline = default_pipeline(opp.entity_id)
        require(opp.pipeline is not None, "RG09", _("Create a pipeline first."), "pipeline")
    if not opp.stage_id:
        opp.stage = first_stage(opp.pipeline)
    require(opp.stage.pipeline_id == opp.pipeline_id, "RG09", _("This stage belongs to another pipeline."), "stage")
    require(opp.stage.kind == "open", "RG10", _("Use « won » or « lost » to close the opportunity."), "stage")
    require(opp.amount >= 0, "RG09", _("The amount cannot be negative."), "amount")
    if opp.account_id and opp.account.kind != "company":
        raise BusinessRuleError("RG08", _("An account is an organization contact."), "account")


def prepare_opportunity(opp: Opportunity, created: bool) -> None:
    previous = None if created or not opp.pk else Opportunity.objects.filter(pk=opp.pk).values_list(
        "stage_id", flat=True).first()
    if created or previous != opp.stage_id:
        opp.probability = opp.stage.probability
        opp.stage_changed_at = timezone.now()
        opp.is_stalled = False
        if not created and previous:
            record_move(opp, previous, None)
    if not opp.account_id and opp.contact_id and opp.contact.company_id:
        opp.account_id = opp.contact.company_id
    if not opp.account_id and opp.contact_id and opp.contact.email:
        opp.account = account_for_email(opp.entity_id, opp.contact.email)
    if not opp.expected_close:
        opp.expected_close = _today() + dt.timedelta(days=int(_p("opportunity.default_close_days", opp.entity_id)))
    weigh(opp)


def weigh(opp: Opportunity) -> None:
    """RG11 — Weighted amount = amount × probability / 100."""
    opp.weighted_amount = (opp.amount * opp.probability / HUNDRED).quantize(Decimal("0.01"))


def record_move(opp: Opportunity, from_stage_id, actor) -> None:
    last = StageChange.objects.filter(opportunity_id=opp.pk).order_by("-created_at").first()
    since = last.created_at if last else opp.created_at
    StageChange.objects.create(entity_id=opp.entity_id, opportunity_id=opp.pk, from_stage_id=from_stage_id,
                               to_stage_id=opp.stage_id, amount=opp.amount, created_by=actor,
                               days_in_stage=max(0, (timezone.now() - since).days) if since else 0)


def _checklist(opp: Opportunity, stage: Stage) -> None:
    missing = [f for f in stage.checklist if getattr(opp, f"{f}_id", getattr(opp, f, None)) in (None, "", 0)]
    require(not missing, "RG12", _("Fill before leaving the stage: %s") % ", ".join(missing))


@transaction.atomic
def move_stage(opp: Opportunity, actor, data) -> Opportunity:
    """F07 / RG10 — Move an open opportunity to another open stage of its pipeline (kanban drag and drop)."""
    opp = Opportunity.objects.select_for_update().get(pk=opp.pk)
    require(opp.status == "open", "RG10", _("A closed opportunity no longer moves: reopen it first."))
    stage = Stage.objects.get(pk=_id(data, "stage_id"), entity_id=opp.entity_id)
    require(stage.pipeline_id == opp.pipeline_id, "RG09", _("This stage belongs to another pipeline."))
    require(stage.kind == "open", "RG10", _("Use « won » or « lost » to close the opportunity."))
    if stage.order > opp.stage.order:
        _checklist(opp, opp.stage)
    previous = opp.stage_id
    if previous == stage.pk:
        return opp
    opp.stage = stage
    opp.probability, opp.stage_changed_at, opp.is_stalled, opp.updated_by = stage.probability, timezone.now(), False, actor
    weigh(opp)
    record_move(opp, previous, actor)
    opp.save()
    emit("crm.opportunity.stage_changed", payload(opp, actor, from_stage_id=previous, to_stage_id=stage.pk))
    return opp


def guard_lose(opp: Opportunity, actor, data) -> None:
    reason = LostReason.objects.filter(pk=_id(data, "lost_reason_id"), entity_id=opp.entity_id).first()
    require(reason is not None or not _p("opportunity.lost_reason_required", opp.entity_id), "RG13",
            _("Choose a lost reason."), "lost_reason_id")
    opp.lost_reason = reason
    opp.competitor = (data.get("competitor") or opp.competitor or "")[:120]


def _close(opp: Opportunity, kind: str, actor) -> None:
    previous = opp.stage_id
    if stage := closing_stage(opp.pipeline, kind):
        opp.stage = stage
    opp.probability = HUNDRED if kind == "won" else Decimal("0")
    opp.closed_on = _today()
    opp.stage_changed_at = timezone.now()
    opp.is_stalled = False
    weigh(opp)
    if opp.stage_id != previous:
        record_move(opp, previous, actor)


def effect_win(opp: Opportunity, actor, data) -> None:
    """RG14 — Won: closing stage, probability 100, quote in module 17 when P09 says so, targets refreshed."""
    _close(opp, "won", actor)
    if _p("opportunity.quote_on_win", opp.entity_id) and not opp.quote_id:
        opp.quote = build_quote(opp, actor)
    transaction.on_commit(lambda: refresh_targets(opp.entity_id, opp.closed_on))


def effect_lose(opp: Opportunity, actor, data) -> None:
    _close(opp, "lost", actor)
    Enrollment.objects.filter(opportunity=opp, status="active").update(status="stopped",
                                                                       status_reason=_("Opportunity lost"))


def effect_reopen(opp: Opportunity, actor, data) -> None:
    """RG15 — Reopened: back to the last open stage it was in."""
    last_open = (StageChange.objects.filter(opportunity=opp, to_stage__kind="open").order_by("-created_at")
                 .values_list("to_stage_id", flat=True).first())
    previous = opp.stage_id
    opp.stage_id = last_open or first_stage(opp.pipeline).pk
    opp.stage = Stage.objects.get(pk=opp.stage_id)
    opp.probability, opp.closed_on, opp.lost_reason = opp.stage.probability, None, None
    opp.stage_changed_at = timezone.now()
    weigh(opp)
    record_move(opp, previous, actor)
    transaction.on_commit(lambda: refresh_targets(opp.entity_id, _today()))


def build_quote(opp: Opportunity, actor):
    """RG14 — A draft quote in module 17 from the lines (or one line with the amount)."""
    from modules.sales import services as sales

    require(opp.account_id or opp.contact_id, "RG14", _("Link an account or a contact to quote."))
    tax = _d(_p("quote.default_tax_rate", opp.entity_id))
    lines = [{"product": ln.product, "label": ln.label, "quantity": ln.quantity, "unit_price": ln.unit_price,
              "discount_percent": ln.discount_percent, "tax_rate": ln.tax_rate} for ln in opp.lines.all()]
    if not lines:
        lines = [{"label": opp.name, "quantity": 1, "unit_price": opp.amount, "tax_rate": tax}]
    return sales.create_document(entity=opp.entity, kind="quote", customer=opp.account or opp.contact, lines=lines,
                                 origin=f"crm:{opp.number or opp.pk}", currency=opp.currency, actor=actor)


def make_quote(opp: Opportunity, actor, data) -> Opportunity:
    """F10 — Quote the opportunity now (draft quote in module 17)."""
    require(not opp.quote_id, "RG14", _("This opportunity already has a quote."))
    opp.quote = build_quote(opp, actor)
    opp.save(update_fields=["quote", "updated_at"])
    emit("crm.opportunity.quoted", payload(opp, actor, quote_id=opp.quote_id))
    return opp


def prepare_line(line: OpportunityLine, created: bool) -> None:
    """RG16 — Line subtotal; the opportunity amount follows its lines (see refresh_amount)."""
    require(line.opportunity.status == "open", "RG16", _("A closed opportunity can no longer change."))
    if line.product_id and not line.label:
        line.label = line.product.name
    if line.product_id and not line.unit_price:
        line.unit_price = getattr(line.product, "sale_price", 0) or 0
    gross = line.quantity * line.unit_price
    line.subtotal = (gross - gross * line.discount_percent / HUNDRED).quantize(Decimal("0.01"))


def refresh_amount(opp_id: int) -> None:
    opp = Opportunity.objects.get(pk=opp_id)
    total = OpportunityLine.objects.filter(opportunity_id=opp_id, archived_at__isnull=True).aggregate(
        s=Sum("subtotal"))["s"] or Decimal("0")
    opp.amount = total
    weigh(opp)
    Opportunity.objects.filter(pk=opp_id).update(amount=opp.amount, weighted_amount=opp.weighted_amount)


# ── Activities (F13–F14) ──────────────────────────────────────────────────────────────────────


def validate_activity(act: Activity) -> None:
    """RG17 — An activity is about a lead, an opportunity or a contact."""
    require(bool(act.lead_id or act.opportunity_id or act.contact_id), "RG17",
            _("Link the activity to a lead, an opportunity or a contact."), "lead")
    if not act.owner_id:
        act.owner_id = (act.opportunity.owner_id if act.opportunity_id else act.lead.owner_id if act.lead_id
                        else None) or act.created_by_id
    if not act.due_on:
        act.due_on = _today() + dt.timedelta(days=act.type.default_days)


def after_activity_saved(act: Activity, created: bool) -> None:
    if act.opportunity_id:
        refresh_next_activity(act.opportunity_id)


def refresh_next_activity(opp_id: int) -> None:
    nxt = (Activity.objects.filter(opportunity_id=opp_id, status="planned", archived_at__isnull=True)
           .order_by("due_on").values_list("due_on", flat=True).first())
    Opportunity.objects.filter(pk=opp_id).update(next_activity_on=nxt)


def effect_done(act: Activity, actor, data) -> None:
    """F13 — Done: outcome kept, last activity of the lead stamped, next step of its sequence planned."""
    act.done_at = timezone.now()
    act.outcome = (data.get("outcome") or act.outcome or "")[:255]
    if act.lead_id:
        Lead.objects.filter(pk=act.lead_id).update(last_activity_at=act.done_at)
        Lead.objects.filter(pk=act.lead_id, status="new").update(status="contacted")
    if act.opportunity_id:
        Opportunity.objects.filter(pk=act.opportunity_id).update(is_stalled=False)
        transaction.on_commit(lambda: refresh_next_activity(act.opportunity_id))
    if act.enrollment_id:
        transaction.on_commit(lambda: advance(Enrollment.objects.get(pk=act.enrollment_id), actor,
                                              replied=bool(data.get("replied"))))


def effect_cancel_activity(act: Activity, actor, data) -> None:
    if act.opportunity_id:
        transaction.on_commit(lambda: refresh_next_activity(act.opportunity_id))


# ── Sequences (F15) ───────────────────────────────────────────────────────────────────────────


def _render(template: str, target) -> str:
    lead = target if isinstance(target, Lead) else None
    name = lead.contact_name if lead else (target.contact.name if target.contact_id else "")
    company = lead.company_name if lead else (target.account.name if target.account_id else "")
    owner = target.owner.get_full_name() if target.owner_id else ""
    out = template or ""
    for key, value in (("name", name), ("company", company), ("owner", owner)):
        out = re.sub(r"\{\{\s*" + key + r"\s*\}\}", value or "", out)
    return out


def _plan_step(enrollment: Enrollment, actor) -> None:
    step = enrollment.sequence.steps.filter(position__gt=enrollment.current_step).order_by("position").first()
    if step is None:
        enrollment.status, enrollment.next_due_on = "finished", None
        enrollment.save(update_fields=["status", "next_due_on", "updated_at"])
        emit("crm.sequence.finished", payload(enrollment, actor))
        return
    target = enrollment.lead or enrollment.opportunity
    due = _today() + dt.timedelta(days=step.delay_days)
    Activity.objects.create(entity_id=enrollment.entity_id, type=step.activity_type, subject=step.subject,
                            due_on=due, note=_render(step.template, target), owner=target.owner,
                            lead=enrollment.lead, opportunity=enrollment.opportunity, enrollment=enrollment,
                            created_by=actor)
    enrollment.current_step, enrollment.next_due_on = step.position, due
    enrollment.save(update_fields=["current_step", "next_due_on", "updated_at"])


def enroll(target, actor, data) -> Enrollment:
    """F15 / RG18 — Put a lead or an opportunity in a follow-up sequence (one active sequence at a time)."""
    sequence = Sequence.objects.get(pk=_id(data, "sequence_id"), entity_id=target.entity_id)
    require(sequence.is_active and sequence.steps.exists(), "RG18", _("This sequence has no step."))
    key = "lead" if isinstance(target, Lead) else "opportunity"
    require(target.status in (OPEN_LEAD if key == "lead" else ("open",)), "RG18",
            _("Only an open record can follow a sequence."))
    require(not Enrollment.objects.filter(**{key: target}, status="active").exists(), "RG18",
            _("Already in an active sequence."))
    enrollment = Enrollment.objects.create(entity_id=target.entity_id, sequence=sequence, created_by=actor,
                                           **{key: target})
    _plan_step(enrollment, actor)
    return enrollment


def advance(enrollment: Enrollment, actor, replied: bool = False) -> None:
    if enrollment.status != "active":
        return
    if replied and enrollment.sequence.stop_on_reply:
        enrollment.status, enrollment.status_reason, enrollment.next_due_on = "finished", _("Prospect answered"), None
        enrollment.save(update_fields=["status", "status_reason", "next_due_on", "updated_at"])
        return
    _plan_step(enrollment, actor)


def effect_stop(enrollment: Enrollment, actor, data) -> None:
    Activity.objects.filter(enrollment=enrollment, status="planned").update(status="cancelled",
                                                                           status_reason=_("Sequence stopped"))


# ── Lead capture (F16) ────────────────────────────────────────────────────────────────────────

CAPTURE_FIELDS = ("contact_name", "job_title", "company_name", "email", "phone", "website", "city", "country",
                  "description", "title")


@transaction.atomic
def submit_form(*, token: str, data: dict, origin: str = "", ip: str | None = None) -> FormSubmission:
    """RG19 — Public submission: active form, allowed website, honeypot, rate limit per IP, a way to reach the
    prospect; then a lead is created (scored, assigned, checked for duplicates)."""
    form = CaptureForm.objects.select_for_update().get(token=token, is_active=True, archived_at__isnull=True)
    sub = FormSubmission(entity_id=form.entity_id, form=form, data={k: str(v)[:500] for k, v in data.items()},
                         origin=origin[:200], ip_address=ip)
    host = re.sub(r"^https?://", "", origin or "").split("/")[0].lower()
    limit = int(_p("capture.max_per_ip_hour", form.entity_id))
    recent = FormSubmission.objects.filter(form__entity_id=form.entity_id, ip_address=ip,
                                           created_at__gte=timezone.now() - dt.timedelta(hours=1)).count() if ip else 0
    if data.get("website_url"):
        sub.rejected = "honeypot"
    elif form.allowed_origins and host not in {o.lower() for o in form.allowed_origins}:
        sub.rejected = "origin"
    elif limit and recent >= limit:
        sub.rejected = "rate_limit"
    elif not (data.get("email") or data.get("phone")):
        sub.rejected = "contact"
    if not sub.rejected:
        fields = {k: str(data[k]).strip()[:200] for k in CAPTURE_FIELDS if data.get(k) and k != "title"}
        title = str(data.get("title") or _("%(form)s — %(who)s") % {
            "form": form.name, "who": fields.get("company_name") or fields.get("contact_name") or fields.get("email")})
        sub.lead = create_lead(entity_id=form.entity_id, title=title, source=form.source, team=form.team,
                               campaign_ref=str(data.get("utm_campaign") or form.campaign_ref)[:120],
                               consent=str(data.get("consent", "")).lower() in ("1", "true", "on", "yes"), **fields)
        CaptureForm.objects.filter(pk=form.pk).update(submissions=form.submissions + 1)
    sub.save()
    return sub


def embed_code(form: CaptureForm, actor, data) -> dict:
    """F16 — HTML snippet to paste on a website (posts to the public endpoint)."""
    from django.conf import settings

    base = getattr(settings, "OMNI_PUBLIC_API_URL", "") or "/api/v1"
    fields = form.fields_spec or ["contact_name", "email", "phone", "company_name"]
    inputs = "\n".join(f'  <input name="{f}" placeholder="{f}">' for f in fields if f in CAPTURE_FIELDS)
    consent = '\n  <label><input type="checkbox" name="consent" value="1"> J\'accepte d\'être recontacté</label>' \
        if form.ask_consent else ""
    html = (f'<form method="post" action="{base}/crm/capture/{form.token}">\n{inputs}{consent}\n'
            '  <input name="website_url" style="display:none" tabindex="-1" autocomplete="off">\n'
            '  <button type="submit">Envoyer</button>\n</form>')
    return {"html": html, "endpoint": f"{base}/crm/capture/{form.token}"}


# ── Pilotage (R01–R06) and scheduled task ─────────────────────────────────────────────────────


def mark_stalled(entity_id: int) -> int:
    """RG20 — An open opportunity with no stage change for the stage's (else pipeline's, else P07) days."""
    default = int(_p("opportunity.stalled_days", entity_id))
    now, flagged = timezone.now(), 0
    for opp in Opportunity.objects.filter(entity_id=entity_id, status="open", is_stalled=False,
                                          archived_at__isnull=True).select_related("stage", "pipeline"):
        days = opp.stage.rotting_days or opp.pipeline.rotting_days or default
        since = opp.stage_changed_at or opp.created_at
        if days and since and (now - since).days >= days:
            Opportunity.objects.filter(pk=opp.pk).update(is_stalled=True)
            emit("crm.opportunity.stalled", payload(opp, None, owner_id=opp.owner_id, days=(now - since).days))
            flagged += 1
    return flagged


def refresh_targets(entity_id: int, on: dt.date | None = None) -> int:
    """R05 — Achieved amount of each target of the month = won opportunities closed that month."""
    on = on or _today()
    n = 0
    for target in SalesTarget.objects.filter(entity_id=entity_id, year=on.year, month=on.month):
        qs = Opportunity.objects.filter(entity_id=entity_id, status="won", closed_on__year=on.year,
                                        closed_on__month=on.month, archived_at__isnull=True)
        if target.user_id:
            qs = qs.filter(owner_id=target.user_id)
        if target.team_id:
            qs = qs.filter(team_id=target.team_id)
        target.achieved = qs.aggregate(s=Sum("amount"))["s"] or Decimal("0")
        target.save(update_fields=["achieved", "updated_at"])
        n += 1
    return n


def funnel(entity_id: int, pipeline_id: int | None = None) -> list[dict]:
    """R01 — Per stage: opportunities that reached it, open now, amount, conversion to the next stage."""
    pipeline = Pipeline.objects.filter(entity_id=entity_id, pk=pipeline_id).first() or default_pipeline(entity_id)
    if pipeline is None:
        return []
    stages = list(pipeline.stages.filter(is_active=True).order_by("order", "id"))
    reached = dict(StageChange.objects.filter(entity_id=entity_id, to_stage__pipeline=pipeline)
                   .values_list("to_stage_id").annotate(n=Count("opportunity_id", distinct=True)))
    open_now = {r["stage_id"]: r for r in Opportunity.objects.filter(
        entity_id=entity_id, pipeline=pipeline, status="open", archived_at__isnull=True).values("stage_id").annotate(
        n=Count("id"), amount=Sum("amount"), weighted=Sum("weighted_amount"))}
    out, opens = [], [s for s in stages if s.kind == "open"]
    for i, s in enumerate(stages):
        n = reached.get(s.pk, 0)
        nxt = reached.get(opens[i + 1].pk, 0) if s.kind == "open" and i + 1 < len(opens) else None
        row = open_now.get(s.pk, {})
        out.append({"stage_id": s.pk, "stage": s.name, "kind": s.kind, "reached": n,
                    "open": row.get("n", 0), "amount": row.get("amount") or Decimal("0"),
                    "weighted": row.get("weighted") or Decimal("0"),
                    "conversion": round(nxt * 100 / n, 1) if n and nxt is not None else None})
    return out


def forecast(entity_id: int, months: int = 6) -> list[dict]:
    """R02 — Weighted pipeline by expected closing month (late opportunities counted in the current month)."""
    start = _today().replace(day=1)
    rows = []
    for i in range(months):
        y, m = divmod(start.month - 1 + i, 12)
        year, month = start.year + y, m + 1
        qs = Opportunity.objects.filter(entity_id=entity_id, status="open", archived_at__isnull=True)
        qs = qs.filter(Q(expected_close__year=year, expected_close__month=month) |
                       (Q(expected_close__lt=start) if i == 0 else Q(pk__in=[])))
        agg = qs.aggregate(amount=Sum("amount"), weighted=Sum("weighted_amount"), n=Count("id"))
        won = Opportunity.objects.filter(entity_id=entity_id, status="won", closed_on__year=year,
                                         closed_on__month=month).aggregate(s=Sum("amount"))["s"]
        rows.append({"month": f"{year}-{month:02d}", "count": agg["n"], "amount": agg["amount"] or Decimal("0"),
                     "weighted": agg["weighted"] or Decimal("0"), "won": won or Decimal("0")})
    return rows


def win_rate(entity_id: int, days: int = 90) -> Decimal:
    since = _today() - dt.timedelta(days=days)
    qs = Opportunity.objects.filter(entity_id=entity_id, status__in=("won", "lost"), closed_on__gte=since)
    closed = qs.count()
    return (Decimal(qs.filter(status="won").count()) * 100 / closed).quantize(Decimal("0.1")) if closed else Decimal(0)


def daily(entity_id: int) -> dict:
    """Scheduled task crm_daily: stalled opportunities, overdue activities, sequences due, targets."""
    overdue = Activity.objects.filter(entity_id=entity_id, status="planned", due_on__lt=_today(),
                                      archived_at__isnull=True)
    for act in overdue.filter(due_on=_today() - dt.timedelta(days=1)):
        emit("crm.activity.overdue", payload(act, None, owner_id=act.owner_id))
    return {"stalled": mark_stalled(entity_id), "overdue": overdue.count(),
            "targets": refresh_targets(entity_id)}


def ensure_activity_type(entity_id: int, code: str) -> ActivityType:
    return ActivityType.objects.filter(entity_id=entity_id, code=code).first() or ActivityType.objects.filter(
        entity_id=entity_id).order_by("order").first()
