"""F05, F06, F21 — candidates: duplicates (RG04), documents (RG13), consent and anonymisation (RG05), export."""
from __future__ import annotations

import calendar
import os
import re
from typing import Any

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core import audit
from omni.core.permissions import PermissionDenied

from .. import permissions as perms
from ..models import Candidate, CandidateDocument, Consent, PoolMember, TalentPool
from ..settings import as_bool, as_int, setting
from .common import actor_or_none, ensure_enabled, is_recruiter, require, touch

FIELDS = ("last_name", "first_names", "email", "phone", "city", "tags", "notes")


def phone_key(phone: str) -> str:
    digits = re.sub(r"\D", "", phone or "")
    return digits[-9:] if len(digits) >= 9 else digits


def duplicates(entity_id: int, email: str = "", phone: str = "", exclude=None) -> list[Candidate]:
    """RG04 — same email (case ignored), then same normalised phone."""
    q = Q()
    if email:
        q |= Q(email__iexact=email.strip())
    if key := phone_key(phone):
        q |= Q(phone_key=key)
    if not q:
        return []
    qs = Candidate.objects.filter(q, entity_id=entity_id, anonymized_at__isnull=True)
    if exclude is not None:
        qs = qs.exclude(pk=exclude.pk)
    return list(qs[:5])


@transaction.atomic
def save_candidate(*, actor, entity_id: int, data: dict[str, Any], candidate: Candidate | None = None,
                   confirm_not_duplicate: str = "", consent: bool = True, system: bool = False) -> Candidate:
    """F05 — create or change a candidate; a duplicate must be confirmed with a reason."""
    ensure_enabled("recruitment", entity_id)
    if not system:
        require(actor, perms.MANAGE, entity_id)
    c = candidate or Candidate(entity_id=entity_id, created_by=actor_or_none(actor))
    if c.anonymized_at:
        raise ValidationError({"candidate": [_("An anonymised candidate cannot change.")]})
    for k, v in data.items():
        if k not in FIELDS:
            raise ValidationError({k: [_("This field cannot be set here.")]})
        setattr(c, k, v.strip() if isinstance(v, str) else v)
    if not c.last_name:
        raise ValidationError({"last_name": [_("This field is required.")]})
    if not (c.email or c.phone):
        raise ValidationError({"email": [_("Give an email or a phone number.")]})
    c.email = (c.email or "").lower()
    c.phone_key = phone_key(c.phone)
    dups = duplicates(entity_id, c.email, c.phone, exclude=c if c.pk else None)
    if dups and not confirm_not_duplicate.strip():
        raise ValidationError({"duplicate": [_("Possible duplicate: %(l)s. Confirm with a reason.") % {
            "l": ", ".join(d.full_name for d in dups)}], "duplicate_ids": [str(d.pk) for d in dups]})
    c.updated_by = actor_or_none(actor)
    c.last_activity_at = timezone.now()
    created = candidate is None
    c.save()
    if created and consent:
        Consent.objects.create(entity_id=entity_id, candidate=c, given_on=timezone.localdate(),
                               months=as_int("retention.months", entity_id), created_by=actor_or_none(actor))
    audit.log(actor=actor, action="recruitment.candidate_saved", obj=c,
              data={"duplicate_confirmed": confirm_not_duplicate.strip() or None})
    return c


@transaction.atomic
def add_document(*, actor, candidate: Candidate, upload, kind: str = "cv") -> CandidateDocument:
    """RG13 — extension and size checked against P06."""
    require(actor, perms.MANAGE, candidate.entity_id)
    ext = os.path.splitext(upload.name)[1].lstrip(".").lower()
    allowed = [e.strip().lower() for e in str(setting("documents.extensions", candidate.entity_id)).split(",")]
    if ext not in allowed:
        raise ValidationError({"file": [_("File type not allowed (%(l)s).") % {"l": ", ".join(allowed)}]})
    if upload.size > as_int("documents.max_mb", candidate.entity_id) * 1024 * 1024:
        raise ValidationError({"file": [_("File too large.")]})
    d = CandidateDocument.objects.create(entity_id=candidate.entity_id, candidate=candidate, kind=kind, file=upload,
                                         name=upload.name[:200], size=upload.size, created_by=actor_or_none(actor))
    touch(candidate)
    return d


def log_document_view(*, actor, document: CandidateDocument) -> None:
    audit.log(actor=actor, action="recruitment.document_viewed", obj=document)


@transaction.atomic
def add_consent(*, actor, candidate: Candidate, scope: str, origin: str = "entry", text: str = "") -> Consent:
    require(actor, perms.MANAGE, candidate.entity_id)
    c = Consent.objects.create(entity_id=candidate.entity_id, candidate=candidate, scope=scope,
                               given_on=timezone.localdate(), origin=origin, text=text,
                               months=as_int("retention.months", candidate.entity_id),
                               created_by=actor_or_none(actor))
    touch(candidate)
    return c


def pool_consent_valid(candidate: Candidate, on=None) -> bool:
    on = on or timezone.localdate()
    return any(_end(c) >= on for c in candidate.consents.filter(scope=Consent.Scope.POOL))


def _end(c: Consent):
    return add_months(c.given_on, c.months)


def add_months(day, months: int):
    m = day.month - 1 + months
    y, mo = day.year + m // 12, m % 12 + 1
    return day.replace(year=y, month=mo, day=min(day.day, calendar.monthrange(y, mo)[1]))


@transaction.atomic
def add_to_pool(*, actor, pool: TalentPool, candidate: Candidate, note: str = "") -> PoolMember:
    """F16 — RG05: a pool consent is required."""
    require(actor, perms.MANAGE, pool.entity_id)
    if pool.entity_id != candidate.entity_id:
        raise ValidationError({"candidate": [_("Unknown value.")]})
    if not pool_consent_valid(candidate):
        raise ValidationError({"consent": [_("Record the candidate's consent to the talent pool first.")]})
    m, _c = PoolMember.objects.get_or_create(pool=pool, candidate=candidate, defaults={"note": note})
    touch(candidate)
    return m


@transaction.atomic
def anonymize(candidate: Candidate) -> Candidate:
    """RG05 — names replaced, contact data, notes and documents erased; applications kept for statistics."""
    c = Candidate.objects.select_for_update().get(pk=candidate.pk)
    if c.anonymized_at:
        return c
    for d in c.documents.all():
        d.file.delete(save=False)
    c.documents.all().delete()
    c.messages.update(subject="—", body="")
    c.pools.all().delete()
    c.last_name, c.first_names = "ANONYME", str(c.pk)[:8]
    c.email = c.phone = c.phone_key = c.city = c.notes = ""
    c.tags = []
    c.anonymized_at = timezone.now()
    c.save()
    for a in c.applications.all():
        a.comments.all().delete()
    audit.log(actor=None, action="recruitment.candidate_anonymized", obj=c)
    return c


def export(*, actor, candidate: Candidate) -> dict:
    """F21 — everything about the candidate; jury evaluations only if P11."""
    if not is_recruiter(actor, candidate.entity_id):
        raise PermissionDenied(perms.MANAGE)
    with_evals = as_bool("export.include_evaluations", candidate.entity_id)
    data = {"candidate": {f: getattr(candidate, f) for f in FIELDS},
            "consents": [{"scope": c.scope, "given_on": c.given_on.isoformat(), "origin": c.origin,
                          "months": c.months} for c in candidate.consents.all()],
            "documents": [{"kind": d.kind, "name": d.name} for d in candidate.documents.all()],
            "applications": [], "messages": [{"subject": m.subject, "body": m.body, "date": m.created_at.isoformat()}
                                             for m in candidate.messages.all()]}
    for a in candidate.applications.select_related("opening", "stage"):
        row = {"opening": a.opening.title, "status": a.status, "stage": a.stage.name,
               "date": a.created_at.isoformat(),
               "moves": [{"to": mv.to_stage.name if mv.to_stage_id else "", "status": mv.status,
                          "at": mv.at.isoformat()} for mv in a.moves.select_related("to_stage")]}
        if with_evals:
            row["evaluations"] = [{"overall": str(e.overall), "recommendation": e.recommendation,
                                   "comment": e.comment} for e in a.evaluations.filter(submitted_at__isnull=False)]
        data["applications"].append(row)
    audit.log(actor=actor, action="recruitment.candidate_exported", obj=candidate)
    return data
