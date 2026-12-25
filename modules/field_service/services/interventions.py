"""Interventions (F04–F10, A01–A12). Public interface for other modules: `request_intervention`."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
import uuid
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.activation import ensure_enabled, is_enabled
from omni.core.errors import InvalidTransition
from omni.core.models import Entity
from omni.core.permissions import PermissionDenied, ensure_perm, entity_members, has_perm
from omni.core.sequences import next_number

from .. import events
from .. import permissions as perms
from .. import settings as conf
from ..models import FailureReason, Intervention, InterventionPart, ServiceSite, ServiceType, Technician, Visit
from ..selectors import busy, dispatches, is_technician, minutes
from ._common import log, required, save
from .resources import create_site

S = Intervention.Status
MAX_SIGNATURE = 200 * 1024
SIGNATURE_PREFIX = "data:image/png;base64,"


def _locked(i: Intervention) -> Intervention:
    return Intervention.objects.select_for_update().select_related("type", "site").get(pk=i.pk)


def _move(i: Intervention, allowed: tuple, to: str) -> None:
    if i.status not in allowed:
        raise InvalidTransition(i.status, to)


def _dispatchers(i: Intervention) -> list[int]:
    return [u.pk for u in entity_members(i.entity_id)
            if has_perm(u, perms.DISPATCH, entity_id=i.entity_id, unit_id=i.unit_id)]


@transaction.atomic
def request_intervention(*, actor, entity_id: int, customer_id, type_id, title: str, site_id=None,
                         site: dict | None = None, description: str = "", priority: str = Intervention.Priority.NORMAL,
                         wanted_by: dt.date | None = None, source: str = "", system: bool = False) -> Intervention:
    """A01 — F04, RG01. A missing site is created from `site` (or from the customer). Public interface."""
    ensure_enabled("field_service", entity_id)
    if not system:
        ensure_perm(actor, perms.REQUEST, entity_id=entity_id)
    title = required(title, "title", _("Give a subject."))
    if priority not in Intervention.Priority.values:
        raise ValidationError({"priority": [_("Unknown priority.")]})
    stype = ServiceType.objects.filter(pk=type_id, entity_id=entity_id, is_active=True).first()
    if stype is None:
        raise ValidationError({"type_id": [_("Choose an active intervention type.")]})
    if site_id:
        place = ServiceSite.objects.filter(pk=site_id, entity_id=entity_id, is_active=True).first()
        if place is None or str(place.customer_id) != str(customer_id):
            raise ValidationError({"site_id": [_("Choose an active site of this customer.")]})
    else:
        place = create_site(actor=actor, entity_id=entity_id, customer_id=customer_id, system=True, **(site or {}))
    entity = Entity.objects.get(pk=entity_id)
    today = timezone.localdate()
    if wanted_by and wanted_by < today:
        raise ValidationError({"wanted_by": [_("The date is in the past.")]})
    i = Intervention.objects.create(
        entity=entity, number=next_number(name="intervention", pattern=conf.pattern(entity_id), entity=entity,
                                          on=today, type_code=stype.prefix),
        customer_id=place.customer_id, site=place, type=stype, title=title, description=description.strip(),
        priority=priority, wanted_by=wanted_by, source=source[:60], requester=actor if getattr(
            actor, "is_authenticated", False) else None, created_by=actor if getattr(actor, "pk", None) else None)
    log(i, actor, "field_service.requested", type=stype.code)
    events.emit(events.REQUESTED, **events.payload(i, actor, title=f"{i.number} {i.title}"))
    return i


def _check_technician(entity_id: int, user_id: int, stype: ServiceType) -> Technician:
    """RG03."""
    tech = Technician.objects.filter(entity_id=entity_id, user_id=user_id).select_related("user").first()
    if tech is None or not tech.is_active:
        raise ValidationError({"technician_id": [_("This person is not an active technician.")]})
    if stype.skill and stype.skill not in tech.skills:
        raise ValidationError({"technician_id": [_("The technician lacks the skill “%(s)s”.") % {"s": stype.skill}]})
    return tech


@transaction.atomic
def schedule_intervention(*, actor, intervention: Intervention, technician_id: int, start: dt.datetime,
                          end: dt.datetime | None = None) -> Intervention:
    """A02/A03 — F05: assign (or reassign) a technician and a slot. RG02, RG03, RG11."""
    i = _locked(intervention)
    if not dispatches(actor, i):
        raise PermissionDenied(perms.DISPATCH)
    _move(i, (S.REQUESTED, S.SCHEDULED), S.SCHEDULED)
    tech = _check_technician(i.entity_id, technician_id, i.type)
    if timezone.is_naive(start):
        start = timezone.make_aware(start)
    minutes_ = i.type.duration_minutes or conf.default_minutes(i.entity_id)
    end = end or start + dt.timedelta(minutes=minutes_)
    if timezone.is_naive(end):
        end = timezone.make_aware(end)
    if end <= start:
        raise ValidationError({"end": [_("The end must be after the start.")]})
    if not conf.allow_overlap(i.entity_id) and busy(technician_id, start, end, exclude=i.pk).exists():
        clash = busy(technician_id, start, end, exclude=i.pk).first()
        raise ValidationError({"start": [_("The technician is already booked (%(n)s).") % {"n": clash.number}]})
    previous = i.technician_id if i.technician_id != technician_id else None
    i.technician_id, i.unit, i.scheduled_start, i.scheduled_end = technician_id, tech.unit, start, end
    i.status = S.SCHEDULED
    save(i, actor, ["technician", "unit", "scheduled_start", "scheduled_end", "status"])
    log(i, actor, "field_service.scheduled", technician_id=technician_id, start=start.isoformat())
    recipients = [technician_id] + ([previous] if previous else [])
    events.emit(events.SCHEDULED, **events.payload(
        i, actor, recipient_ids=recipients, previous_technician_id=previous, start=start.isoformat(),
        title=_("Intervention %(n)s on %(d)s") % {
            "n": i.number, "d": timezone.localtime(start).strftime("%d/%m %H:%M")}))
    return i


def _require_technician(actor, i: Intervention) -> None:
    if not is_technician(actor, i):
        raise PermissionDenied(perms.EXECUTE)


@transaction.atomic
def start_travel(*, actor, intervention: Intervention, occurred_at=None) -> Intervention:
    """A04 (occurred_at: sent later by the offline mode)."""
    i = _locked(intervention)
    _require_technician(actor, i)
    _move(i, (S.SCHEDULED,), S.TRAVELLING)
    i.status, i.travel_started_at = S.TRAVELLING, occurred(occurred_at)
    save(i, actor, ["status", "travel_started_at"])
    log(i, actor, "field_service.travel_started")
    events.emit(events.STARTED, **events.payload(i, actor))
    return i


def distance_m(lat1, lng1, lat2, lng2) -> float:
    """Haversine distance in metres."""
    p1, p2 = math.radians(float(lat1)), math.radians(float(lat2))
    dp, dl = p2 - p1, math.radians(float(lng2) - float(lng1))
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 6_371_000 * 2 * math.asin(math.sqrt(a))


def _decimal(value, field: str) -> Decimal | None:
    if value in (None, ""):
        return None
    try:
        return Decimal(str(value)).quantize(Decimal("0.000001"))
    except InvalidOperation:
        raise ValidationError({field: [_("Enter a number.")]}) from None


OFFLINE_MAX = dt.timedelta(hours=72)


def occurred(value, *, after: dt.datetime | None = None) -> dt.datetime:
    """Time of an action recorded offline on the technician's phone and sent later (≤ 72 h ago, never in the
    future, never before the previous step); now when not given."""
    now = timezone.now()
    if value in (None, ""):
        return now
    from django.utils.dateparse import parse_datetime
    at = parse_datetime(str(value))
    if at is None:
        raise ValidationError({"occurred_at": [_("Invalid date and time.")]})
    if timezone.is_naive(at):
        at = timezone.make_aware(at)
    if at > now + dt.timedelta(minutes=5) or at < now - OFFLINE_MAX or (after and at < after):
        raise ValidationError({"occurred_at": [_("Time out of range for an offline action.")]})
    return min(at, now)


@transaction.atomic
def arrive(*, actor, intervention: Intervention, latitude=None, longitude=None, occurred_at=None) -> Intervention:
    """A05 — RG09: arrival away from the site is flagged, never refused."""
    i = _locked(intervention)
    _require_technician(actor, i)
    _move(i, (S.SCHEDULED, S.TRAVELLING), S.ON_SITE)
    lat, lng = _decimal(latitude, "latitude"), _decimal(longitude, "longitude")
    far = False
    limit = conf.max_distance_m(i.entity_id)
    if limit and lat is not None and lng is not None and i.site.latitude is not None and i.site.longitude is not None:
        far = distance_m(lat, lng, i.site.latitude, i.site.longitude) > limit
    at = occurred(occurred_at, after=i.travel_started_at)
    i.status, i.arrived_at, i.arrival_lat, i.arrival_lng, i.arrived_far = S.ON_SITE, at, lat, lng, far
    save(i, actor, ["status", "arrived_at", "arrival_lat", "arrival_lng", "arrived_far"])
    log(i, actor, "field_service.arrived", far=far)
    return i


def _answers(i: Intervention, answers: dict) -> dict:
    """RG05 — keep only known points, coerce types, require mandatory ones."""
    answers = answers or {}
    out, missing = {}, []
    for point in i.type.checklist:
        key, value = point["key"], answers.get(point["key"])
        if point["kind"] == "bool":
            value = None if value in (None, "") else value in (True, "true", "on", "1", 1)
        elif point["kind"] == "number" and value not in (None, ""):
            try:
                value = float(value)
            except (TypeError, ValueError):
                raise ValidationError({"checklist": [_("“%(l)s” must be a number.") % {"l": point["label"]}]}) from None
        elif isinstance(value, str):
            value = value.strip()
        if value in (None, ""):
            if point.get("required"):
                missing.append(point["label"])
            continue
        out[key] = value
    if missing:
        raise ValidationError({"checklist": [_("Fill in: %(p)s.") % {"p": ", ".join(missing)}]})
    return out


def _parts(parts) -> list[tuple[str, Decimal, Decimal | None, uuid.UUID | None]]:
    out = []
    for n, p in enumerate(parts or [], start=1):
        label = str(p.get("label", "")).strip()
        try:
            qty = Decimal(str(p.get("quantity", ""))).quantize(Decimal("0.001"))
            cost = Decimal(str(p["unit_cost"])).quantize(Decimal("0.01")) \
                if p.get("unit_cost") not in (None, "") else None
        except InvalidOperation:
            raise ValidationError({"parts": [_("Line %(n)s: invalid number.") % {"n": n}]}) from None
        if not label and p.get("product_id") not in (None, ""):
            label = "?"   # replaced by the product's name in complete_intervention
        if not label or qty <= 0 or (cost is not None and cost < 0):
            raise ValidationError({"parts": [_("Line %(n)s: label, positive quantity, cost ≥ 0.") % {"n": n}]})
        try:
            product_id = uuid.UUID(str(p["product_id"])) if p.get("product_id") not in (None, "") else None
        except (TypeError, ValueError):
            raise ValidationError({"parts": [_("Line %(n)s: unknown product.") % {"n": n}]}) from None
        out.append((label[:200], qty, cost, product_id))
    return out


def report_digest(i: Intervention, parts: list) -> str:
    """Proof bound to the signature: SHA-256 of the report, the answers and the parts."""
    body = json.dumps({"number": i.number, "report": i.report, "answers": i.checklist_answers,
                       "parts": [[label, str(q), str(c) if c is not None else None] for label, q, c, *_ in parts]},
                      sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(body.encode()).hexdigest()


@transaction.atomic
def complete_intervention(*, actor, intervention: Intervention, report: str, checklist: dict | None = None,
                          parts: list | None = None, signed_by: str = "", signature: str = "",
                          customer_absent_reason: str = "", occurred_at=None) -> Intervention:
    """A07–A09 — F07: RG04 report and signature (or absence), RG05 checklist."""
    i = _locked(intervention)
    _require_technician(actor, i)
    _move(i, (S.ON_SITE,), S.DONE)
    i.report = required(report, "report", _("Write the report."))
    i.checklist_answers = _answers(i, checklist or {})
    lines = _parts(parts)
    signature, absent = (signature or "").strip(), (customer_absent_reason or "").strip()
    now = occurred(occurred_at, after=i.arrived_at)
    if signature:
        if not signature.startswith(SIGNATURE_PREFIX) or len(signature) > MAX_SIGNATURE:
            raise ValidationError({"signature": [_("Invalid signature image (PNG, 200 KB max).")]})
        i.signed_by = required(signed_by, "signed_by", _("Give the name of the person who signs."))[:120]
        i.signature_image, i.signed_at = signature, now
    elif i.type.requires_signature:
        if not absent:
            raise ValidationError({"signature": [_("Get the customer's signature or explain their absence.")]})
        i.customer_absent_reason = absent[:300]
    from modules.products.models import Product
    known = set(Product.objects.filter(entity_id=i.entity_id, pk__in=[p for *_, p in lines if p])
                .values_list("pk", flat=True))
    if any(p and p not in known for *_, p in lines):
        raise ValidationError({"parts": [_("Unknown product.")]})
    names = dict(Product.objects.filter(pk__in=known).values_list("pk", "name"))
    lines = [(names[p][:200] if p and label == "?" else label, q, c, p) for label, q, c, p in lines]
    InterventionPart.objects.bulk_create([
        InterventionPart(entity_id=i.entity_id, intervention=i, label=label, quantity=q, unit_cost=c,
                         product_id=p, created_by=actor) for label, q, c, p in lines])
    i.report_hash = report_digest(i, lines)
    i.status, i.finished_at = S.DONE, now
    save(i, actor, ["report", "checklist_answers", "signed_by", "signature_image", "signed_at",
                    "customer_absent_reason", "report_hash", "status", "finished_at"])
    Visit.objects.create(entity_id=i.entity_id, intervention=i, technician_id=i.technician_id,
                         scheduled_start=i.scheduled_start, outcome=Visit.Outcome.DONE, at=now, created_by=actor)
    log(i, actor, "field_service.done", parts=len(lines), signed=bool(signature))
    recipients = sorted({*_dispatchers(i), *([i.requester_id] if i.requester_id else [])} - {actor.pk})
    events.emit(events.DONE, **events.payload(i, actor, recipient_ids=recipients,
                                              title=_("Intervention %(n)s done") % {"n": i.number}))
    return i


@transaction.atomic
def fail_visit(*, actor, intervention: Intervention, reason_id, comment: str = "") -> Intervention:
    """A06 — F08, RG07: back to « requested », slot cleared, attempts + 1."""
    i = _locked(intervention)
    if not (is_technician(actor, i) or dispatches(actor, i)):
        raise PermissionDenied(perms.EXECUTE)
    _move(i, Intervention.ACTIVE, S.REQUESTED)
    reason = FailureReason.objects.filter(pk=reason_id, entity_id=i.entity_id, is_active=True).first()
    if reason is None:
        raise ValidationError({"reason_id": [_("Choose a reason.")]})
    Visit.objects.create(entity_id=i.entity_id, intervention=i, technician_id=i.technician_id,
                         scheduled_start=i.scheduled_start, outcome=Visit.Outcome.FAILED, reason=reason,
                         comment=comment.strip(), at=timezone.now(), created_by=actor)
    technician = i.technician_id
    i.status, i.attempts = S.REQUESTED, i.attempts + 1
    i.technician, i.unit, i.scheduled_start, i.scheduled_end = None, None, None, None
    i.travel_started_at = i.arrived_at = i.arrival_lat = i.arrival_lng = None
    i.arrived_far = False
    save(i, actor, ["status", "attempts", "technician", "unit", "scheduled_start", "scheduled_end",
                    "travel_started_at", "arrived_at", "arrival_lat", "arrival_lng", "arrived_far"])
    log(i, actor, "field_service.visit_failed", reason=reason.code, technician_id=technician)
    events.emit(events.VISIT_FAILED, **events.payload(
        i, actor, recipient_ids=[u for u in _dispatchers(i) if u != actor.pk], reason=reason.code,
        title=_("Failed visit for %(n)s: %(r)s") % {"n": i.number, "r": reason.label()}))
    return i


@transaction.atomic
def validate_intervention(*, actor, intervention: Intervention, billable: bool = True) -> Intervention:
    """A10 — F09, RG06. Emits the billable lines for a billing add-on."""
    i = _locked(intervention)
    if not dispatches(actor, i):
        raise PermissionDenied(perms.DISPATCH)
    _move(i, (S.DONE,), S.CLOSED)
    i.travel_minutes, i.work_minutes = minutes(i)
    i.billable, i.status, i.closed_at = bool(billable), S.CLOSED, timezone.now()
    save(i, actor, ["travel_minutes", "work_minutes", "billable", "status", "closed_at"])
    log(i, actor, "field_service.closed", billable=i.billable)
    lines = []
    if i.billable:
        hours = Decimal(i.work_minutes or 0) / 60
        lines.append({"kind": "labour", "label": f"{i.type.label()} — {i.number}",
                      "quantity": str(hours.quantize(Decimal("0.01"))), "unit": "h"})
        lines += [{"kind": "part", "label": p.label, "quantity": str(p.quantity),
                   "unit_cost": str(p.unit_cost) if p.unit_cost is not None else None} for p in i.parts.all()]
    events.emit(events.CLOSED, **events.payload(i, actor, billable=i.billable, lines=lines,
                                                travel_minutes=i.travel_minutes, work_minutes=i.work_minutes))
    return i


@transaction.atomic
def cancel_intervention(*, actor, intervention: Intervention, reason: str) -> Intervention:
    """A11 — F10."""
    i = _locked(intervention)
    if not dispatches(actor, i):
        raise PermissionDenied(perms.DISPATCH)
    _move(i, Intervention.OPEN, S.CANCELLED)
    i.cancel_reason = required(reason, "reason", _("Give the reason."))
    i.status = S.CANCELLED
    save(i, actor, ["cancel_reason", "status"])
    log(i, actor, "field_service.cancelled", reason=i.cancel_reason)
    events.emit(events.CANCELLED, **events.payload(
        i, actor, recipient_ids=[i.technician_id] if i.technician_id else []))
    return i


def remind_late(today: dt.date | None = None) -> int:
    """A12 — F12: scheduled before today and never started; requests past their wanted date. Once a day."""
    today = today or timezone.localdate()
    start_of_day = timezone.make_aware(dt.datetime.combine(today, dt.time.min))
    late = Intervention.objects.filter(status=S.SCHEDULED, scheduled_start__lt=start_of_day) | \
        Intervention.objects.filter(status=S.REQUESTED, wanted_by__lt=today)
    sent = 0
    for i in late.exclude(last_reminded_on=today).select_related("type"):
        if not is_enabled("field_service", i.entity_id) or not conf.reminders_enabled(i.entity_id):
            continue
        with transaction.atomic():
            Intervention.objects.filter(pk=i.pk).update(last_reminded_on=today)
            events.emit(events.LATE, **events.payload(
                i, None, recipient_ids=_dispatchers(i),
                title=_("Intervention %(n)s is late") % {"n": i.number}))
        sent += 1
    return sent
