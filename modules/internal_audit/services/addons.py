"""Add-ons of module 118 (docs/01-cadrage.md §6): supporting documents, risk register, audit committee,
auditors' time. Same rules as the core: rights through selectors, every write logged."""
from __future__ import annotations

import datetime as dt
import os
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.permissions import PermissionDenied, ensure_perm

from .. import permissions as perms
from .. import selectors
from ..models import Audit, AuditableArea, AuditDocument, CommitteeMeeting, Finding, RiskItem, TimeEntry
from ._common import log, required

MAX_BYTES = 20 * 1024 * 1024
EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".docx", ".xlsx", ".csv", ".txt", ".msg", ".eml", ".zip"}
DONE = (Audit.Status.CLOSED, Audit.Status.CANCELLED)


def _work_on(actor, a: Audit) -> None:
    if not selectors.audits(actor, a):
        raise PermissionDenied(perms.AUDIT)
    if a.status in DONE:
        raise ValidationError({"audit": [_("The engagement is closed.")]})


# ── audit_documents ─────────────────────────────────────────────────────────────────────


@transaction.atomic
def add_document(*, actor, audit: Audit, upload, title: str = "", finding_id=None) -> AuditDocument:
    """A team member attaches evidence; type and size are checked (T12), the file is served only by the API."""
    _work_on(actor, audit)
    if upload is None:
        raise ValidationError({"file": [_("Choose a file.")]})
    ext = os.path.splitext(upload.name)[1].lower()
    if ext not in EXTENSIONS:
        raise ValidationError({"file": [_("File type not allowed: %(e)s") % {"e": ext or "?"}]})
    if upload.size > MAX_BYTES:
        raise ValidationError({"file": [_("The file exceeds 20 MB.")]})
    finding = Finding.objects.get(pk=finding_id, audit=audit) if finding_id else None
    doc = AuditDocument.objects.create(
        entity_id=audit.entity_id, audit=audit, finding=finding, title=(title or upload.name)[:200], file=upload,
        size=upload.size, content_type=getattr(upload, "content_type", "") or "", uploaded_by=actor,
        created_by=actor)
    log(audit, actor, "internal_audit.document_added", title=doc.title)
    return doc


def can_read_document(user, doc: AuditDocument) -> bool:
    return selectors.sees_working_papers(user, doc.audit)


@transaction.atomic
def remove_document(*, actor, doc: AuditDocument) -> None:
    _work_on(actor, doc.audit)
    log(doc.audit, actor, "internal_audit.document_removed", title=doc.title)
    doc.file.delete(save=False)
    doc.delete()


# ── audit_risk_register ─────────────────────────────────────────────────────────────────


def _scale(value, field: str) -> int:
    try:
        v = int(value)
    except (TypeError, ValueError):
        v = 0
    if not 1 <= v <= 5:
        raise ValidationError({field: [_("Rate from 1 to 5.")]})
    return v


@transaction.atomic
def save_risk(*, actor, entity_id: int, data: dict, risk: RiskItem | None = None) -> RiskItem:
    """Create or reassess a risk. Residual risk cannot exceed the inherent risk (controls never add risk)."""
    ensure_perm(actor, perms.MANAGE, entity_id=entity_id)
    r = risk or RiskItem(entity_id=entity_id, created_by=actor)
    r.code = required(data.get("code", r.code), "code", _("Give a code.")).upper()[:20]
    r.title = required(data.get("title", r.title), "title", _("Give a title."))
    for f in ("description", "controls"):
        if f in data:
            setattr(r, f, str(data[f] or ""))
    for f in ("likelihood", "impact", "residual_likelihood", "residual_impact"):
        setattr(r, f, _scale(data.get(f, getattr(r, f)), f))
    if r.residual_score > r.score:
        raise ValidationError({"residual_impact": [_("The residual risk cannot exceed the inherent risk.")]})
    if (t := data.get("treatment")) is not None:
        if t not in RiskItem.Treatment.values:
            raise ValidationError({"treatment": [_("Unknown treatment.")]})
        r.treatment = t
    if "area_id" in data:
        r.area = AuditableArea.objects.get(pk=data["area_id"], entity_id=entity_id) if data["area_id"] else None
    if "owner_id" in data:
        r.owner_id = data["owner_id"] or None
    if "is_active" in data:
        r.is_active = data["is_active"] in (True, "true", "on", "1", 1)
    if RiskItem.objects.filter(entity_id=entity_id, code=r.code).exclude(pk=r.pk).exists():
        raise ValidationError({"code": [_("This code is already used.")]})
    r.assessed_on = timezone.localdate()
    r.updated_by = actor
    r.save()
    log(r, actor, "internal_audit.risk_saved", code=r.code, score=r.score, residual=r.residual_score)
    return r


def heat_map(entity_id: int) -> list[list[int]]:
    """5×5 counts of active risks: rows = impact 5→1, columns = likelihood 1→5 (residual risk)."""
    grid = [[0] * 5 for _ in range(5)]
    for li, im in RiskItem.objects.filter(entity_id=entity_id, is_active=True).values_list(
            "residual_likelihood", "residual_impact"):
        grid[5 - im][li - 1] += 1
    return grid


# ── audit_committee ─────────────────────────────────────────────────────────────────────


@transaction.atomic
def save_meeting(*, actor, entity_id: int, data: dict, meeting: CommitteeMeeting | None = None) -> CommitteeMeeting:
    ensure_perm(actor, perms.MANAGE, entity_id=entity_id)
    m = meeting or CommitteeMeeting(entity_id=entity_id, created_by=actor)
    if m.status == CommitteeMeeting.Status.HELD and meeting:
        raise ValidationError({"status": [_("The minutes of a held meeting can no longer be changed.")]})
    m.title = required(data.get("title", m.title), "title", _("Give a title."))
    try:
        m.date = dt.date.fromisoformat(str(data.get("date") or m.date))
    except ValueError:
        raise ValidationError({"date": [_("Use YYYY-MM-DD.")]}) from None
    for f in ("attendees", "agenda"):
        if f in data:
            setattr(m, f, str(data[f] or ""))
    m.updated_by = actor
    m.save()
    if "audit_ids" in data:
        m.audits.set(Audit.objects.filter(entity_id=entity_id, pk__in=data["audit_ids"] or []))
    log(m, actor, "internal_audit.meeting_saved", date=str(m.date))
    return m


@transaction.atomic
def hold_meeting(*, actor, meeting: CommitteeMeeting, minutes: str, decisions: str = "") -> CommitteeMeeting:
    """The meeting is held: minutes required, then locked (record of the committee's oversight)."""
    ensure_perm(actor, perms.MANAGE, entity_id=meeting.entity_id)
    if meeting.status == CommitteeMeeting.Status.HELD:
        raise ValidationError({"status": [_("Already held.")]})
    if meeting.date > timezone.localdate():
        raise ValidationError({"date": [_("The meeting has not taken place yet.")]})
    meeting.minutes = required(minutes, "minutes", _("Write the minutes."))
    meeting.decisions = decisions or ""
    meeting.status = CommitteeMeeting.Status.HELD
    meeting.updated_by = actor
    meeting.save()
    log(meeting, actor, "internal_audit.meeting_held", date=str(meeting.date))
    return meeting


# ── audit_time ──────────────────────────────────────────────────────────────────────────


@transaction.atomic
def log_time(*, actor, audit: Audit, date: dt.date, hours, activity: str = "fieldwork", note: str = "",
             auditor_id: int | None = None) -> TimeEntry:
    """An auditor logs hours on the engagement. Not in the future, at most 24 h a day all engagements included;
    a manager may log for a team member."""
    _work_on(actor, audit)
    auditor_id = auditor_id or actor.pk
    if auditor_id != actor.pk and not selectors.manages(actor, audit):
        raise PermissionDenied(perms.MANAGE)
    if auditor_id != audit.lead_id and not audit.team.filter(pk=auditor_id).exists():
        raise ValidationError({"auditor_id": [_("Only a member of the audit team can log time.")]})
    try:
        h = Decimal(str(hours)).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        h = Decimal(0)
    if not Decimal(0) < h <= 24:
        raise ValidationError({"hours": [_("Between 0 and 24 hours.")]})
    if date > timezone.localdate():
        raise ValidationError({"date": [_("Time cannot be logged in advance.")]})
    if activity not in TimeEntry.Activity.values:
        raise ValidationError({"activity": [_("Unknown activity.")]})
    day = TimeEntry.objects.filter(entity_id=audit.entity_id, auditor_id=auditor_id, date=date).aggregate(
        s=Sum("hours"))["s"] or Decimal(0)
    if day + h > 24:
        raise ValidationError({"hours": [_("More than 24 hours on %(d)s.") % {"d": date.strftime("%d/%m/%Y")}]})
    e = TimeEntry.objects.create(entity_id=audit.entity_id, audit=audit, auditor_id=auditor_id, date=date, hours=h,
                                 activity=activity, note=note[:300], created_by=actor)
    log(audit, actor, "internal_audit.time_logged", hours=str(h), auditor=auditor_id)
    return e


@transaction.atomic
def set_budget(*, actor, audit: Audit, hours) -> Audit:
    if not selectors.is_lead(actor, audit):
        raise PermissionDenied(perms.MANAGE)
    try:
        audit.budget_hours = Decimal(str(hours)) if hours not in (None, "") else None
    except InvalidOperation:
        raise ValidationError({"budget_hours": [_("Give a number of hours.")]}) from None
    if audit.budget_hours is not None and audit.budget_hours <= 0:
        raise ValidationError({"budget_hours": [_("Give a number of hours.")]})
    audit.updated_by = actor
    audit.save(update_fields=["budget_hours", "updated_by", "updated_at"])
    log(audit, actor, "internal_audit.budget_set", hours=str(audit.budget_hours))
    return audit


def time_summary(audit: Audit) -> dict:
    qs = audit.time_entries.all()
    spent = qs.aggregate(s=Sum("hours"))["s"] or Decimal(0)
    by_activity = {k: v for k, v in qs.values_list("activity").annotate(s=Sum("hours")).values_list("activity", "s")}
    return {"budget": audit.budget_hours, "spent": spent,
            "used_rate": round(spent * 100 / audit.budget_hours, 1) if audit.budget_hours else None,
            "by_activity": by_activity}
