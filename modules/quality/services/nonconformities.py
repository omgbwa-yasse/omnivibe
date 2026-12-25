"""Non-conformities and complaints (F03, F04, F07, F08). One function per activity of docs/04-activites.md."""
from __future__ import annotations

import datetime as dt

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.activation import ensure_enabled
from omni.core.errors import InvalidTransition
from omni.core.models import Entity
from omni.core.permissions import PermissionDenied, ensure_perm, entity_members, has_perm
from omni.core.sequences import next_number

from .. import events
from .. import permissions as perms
from .. import settings as conf
from ..models import SEVERITY_RANK, Action, NcCategory, NonConformity, Process, Severity
from ..selectors import handles, manages
from ._common import log, required, save

S = NonConformity.Status
TEXT_FIELDS = ("title", "description", "customer", "customer_response", "correction", "root_cause")


def _payload(nc: NonConformity, actor, **extra) -> dict:
    return {"id": str(nc.id), "number": nc.number, "entity_id": nc.entity_id, "status": nc.status,
            "severity": nc.severity, "actor_id": getattr(actor, "pk", None), "link": f"/quality/nc/{nc.id}", **extra}


@transaction.atomic
def create_nonconformity(*, actor, entity_id: int, title: str, source: str = NonConformity.Source.INTERNAL,
                         description: str = "", category_id: int | None = None, process_id=None,
                         severity: str | None = None, detected_on: dt.date | None = None, customer: str = "",
                         correction: str = "", source_ref: str = "", cost=None) -> NonConformity:
    """A01 — F03; RG01 number, RG07 owner. Public interface (module 118 passes source="audit")."""
    ensure_enabled("quality", entity_id)
    ensure_perm(actor, perms.DECLARE, entity_id=entity_id)
    entity = Entity.objects.get(pk=entity_id)
    category = NcCategory.objects.filter(pk=category_id, entity_id=entity_id, is_active=True).first() \
        if category_id else None
    if category_id and category is None:
        raise ValidationError({"category_id": [_("Choose an active category.")]})
    process = Process.objects.filter(pk=process_id, entity_id=entity_id, is_active=True).first() \
        if process_id else None
    if process_id and process is None:
        raise ValidationError({"process_id": [_("Choose an active process.")]})
    if source not in NonConformity.Source.values:
        raise ValidationError({"source": [_("Unknown source.")]})
    severity = severity or (category.default_severity if category else Severity.MINOR)
    if severity not in Severity.values:
        raise ValidationError({"severity": [_("Unknown severity.")]})
    if source == NonConformity.Source.CUSTOMER and not (customer or "").strip():
        raise ValidationError({"customer": [_("Name the customer who complains.")]})
    detected_on = detected_on or timezone.localdate()
    if detected_on > timezone.localdate():
        raise ValidationError({"detected_on": [_("The date cannot be in the future.")]})
    owner_id = process.owner_id if process and process.owner_id else actor.pk           # RG07
    nc = NonConformity(entity=entity, title=required(title, "title", _("Give a title.")), description=description,
                       source=source, source_ref=source_ref, category=category, process=process, severity=severity,
                       detected_on=detected_on, reporter=actor, owner_id=owner_id, customer=customer.strip(),
                       correction=correction, cost=cost, created_by=actor, updated_by=actor)
    nc.number = next_number(name="quality.nc", pattern=conf.pattern(entity, "nc"), entity=entity,
                            on=detected_on, reset="yearly")
    nc.full_clean(exclude=["entity", "created_by", "updated_by", "reporter", "owner"])
    nc.save()
    log(nc, actor, events.NC_DECLARED, source=source, severity=severity)
    events.emit(events.NC_DECLARED, **_payload(
        nc, actor, recipient_ids=[owner_id] if owner_id != actor.pk else [],
        title=_("Non-conformity %(n)s: %(t)s") % {"n": nc.number, "t": nc.title}))
    return nc


def _locked(nc: NonConformity) -> NonConformity:
    return NonConformity.objects.select_for_update().select_related("process").get(pk=nc.pk)


def _require_handle(actor, nc: NonConformity) -> None:
    if not handles(actor, nc):
        raise PermissionDenied(perms.HANDLE)


@transaction.atomic
def start_analysis(*, actor, nc: NonConformity) -> NonConformity:
    """A02."""
    nc = _locked(nc)
    _require_handle(actor, nc)
    if nc.status != S.DECLARED:
        raise InvalidTransition(nc.status, S.ANALYSIS)
    nc.status = S.ANALYSIS
    save(nc, actor, ["status"])
    log(nc, actor, events.NC_ANALYSIS_STARTED)
    events.emit(events.NC_ANALYSIS_STARTED, **_payload(nc, actor))
    return nc


ANALYSIS_FIELDS = ("title", "description", "category_id", "process_id", "severity", "customer", "customer_response",
                   "correction", "disposition", "analysis_method", "causes_5m", "root_cause", "cost", "owner_id")


@transaction.atomic
def update_analysis(*, actor, nc: NonConformity, changes: dict) -> NonConformity:
    """A03 — F04; a closed or cancelled NC is frozen (RG06); owner change needs manage."""
    nc = _locked(nc)
    _require_handle(actor, nc)
    if not nc.is_open:
        raise InvalidTransition(nc.status, "update")
    changes = {k: v for k, v in changes.items() if k in ANALYSIS_FIELDS}
    if "owner_id" in changes:
        if not manages(actor, nc):
            raise PermissionDenied(perms.MANAGE)
        if changes["owner_id"] not in {u.pk for u in entity_members(nc.entity_id)}:
            raise ValidationError({"owner_id": [_("Choose a member of the entity.")]})
    if "causes_5m" in changes:
        bad = set(changes["causes_5m"] or []) - set(NonConformity.CAUSES_5M)
        if bad:
            raise ValidationError({"causes_5m": [_("Unknown cause family: %(x)s") % {"x": ", ".join(sorted(bad))}]})
    if changes.get("category_id") and not NcCategory.objects.filter(pk=changes["category_id"],
                                                                    entity_id=nc.entity_id).exists():
        raise ValidationError({"category_id": [_("Choose a category of the entity.")]})
    if changes.get("process_id") and not Process.objects.filter(pk=changes["process_id"],
                                                                entity_id=nc.entity_id).exists():
        raise ValidationError({"process_id": [_("Choose a process of the entity.")]})
    for k, v in changes.items():
        setattr(nc, k, v.strip() if k in TEXT_FIELDS and isinstance(v, str) else v)
    if nc.source == NonConformity.Source.CUSTOMER and not nc.customer:
        raise ValidationError({"customer": [_("Name the customer who complains.")]})
    nc.full_clean(exclude=["entity", "created_by", "updated_by", "reporter", "owner", "category", "process"])
    save(nc, actor, list(changes))
    log(nc, actor, "quality.nc_updated", fields=sorted(changes))
    return nc


def analysis_required(nc: NonConformity) -> bool:
    """RG02."""
    return SEVERITY_RANK[nc.severity] >= SEVERITY_RANK[conf.analysis_required_from(nc.entity_id)]


def check_can_plan(nc: NonConformity) -> None:
    if not nc.is_open:
        raise InvalidTransition(nc.status, S.IN_TREATMENT)
    if analysis_required(nc) and not nc.root_cause.strip():
        raise ValidationError({"root_cause": [_("Analyse the root cause before planning actions (%(s)s).") % {
            "s": nc.get_severity_display()}]})


def refresh_status(nc: NonConformity, actor) -> None:
    """RG03, RG05 — called after every action change, inside the caller's transaction."""
    nc = _locked(nc)
    if not nc.is_open:
        return
    acts = list(nc.actions.exclude(status=Action.Status.CANCELLED))
    current = [a for a in acts if not _superseded(a, acts)]
    V = Action.Status.VERIFIED
    if not current:
        new = S.ANALYSIS if nc.status in (S.IN_TREATMENT, S.TO_VERIFY) else nc.status
    elif any(a.status in Action.OPEN or (a.status == V and a.effective is False) for a in current):
        new = S.IN_TREATMENT                                   # RG05: an ineffective action needs a new one
    elif all(a.status == V for a in current):
        new = S.CLOSED
    else:
        new = S.TO_VERIFY                                      # RG03
    if new == nc.status:
        return
    nc.status = new
    fields = ["status"]
    if new == S.CLOSED:
        nc.closed_at = timezone.now()
        fields.append("closed_at")
    save(nc, actor, fields)
    if new == S.TO_VERIFY:
        verifiers = [u.pk for u in entity_members(nc.entity_id)
                     if has_perm(u, perms.VERIFY, entity_id=nc.entity_id)]
        log(nc, actor, events.NC_TO_VERIFY)
        events.emit(events.NC_TO_VERIFY, **_payload(nc, actor, recipient_ids=verifiers,
                                                     title=_("%(n)s: actions to verify") % {"n": nc.number}))
    elif new == S.CLOSED:
        log(nc, actor, events.NC_CLOSED)
        events.emit(events.NC_CLOSED, **_payload(nc, actor, recipient_ids=[nc.reporter_id] if nc.reporter_id else [],
                                                 title=_("Non-conformity %(n)s closed") % {"n": nc.number}))


def _superseded(a: Action, acts: list[Action]) -> bool:
    """An ineffective action is superseded by any action created after it (RG05: a new action is needed)."""
    return a.effective is False and any(b.created_at > a.created_at for b in acts)


@transaction.atomic
def close_minor(*, actor, nc: NonConformity) -> NonConformity:
    """F07 — P06: a minor NC without action is closed by its correction alone."""
    nc = _locked(nc)
    if not manages(actor, nc):
        raise PermissionDenied(perms.MANAGE)
    if nc.status not in (S.DECLARED, S.ANALYSIS) or nc.severity != Severity.MINOR:
        raise InvalidTransition(nc.status, S.CLOSED)
    if not conf.close_minor_without_action(nc.entity_id):
        raise ValidationError({"__all__": [_("Closing without action is disabled (P06).")]})
    if nc.actions.exclude(status=Action.Status.CANCELLED).exists():
        raise ValidationError({"__all__": [_("This non-conformity has actions: verify them.")]})
    if not nc.correction.strip():
        raise ValidationError({"correction": [_("Describe the correction.")]})
    nc.status, nc.closed_at = S.CLOSED, timezone.now()
    save(nc, actor, ["status", "closed_at"])
    log(nc, actor, events.NC_CLOSED, minor=True)
    events.emit(events.NC_CLOSED, **_payload(nc, actor, recipient_ids=[nc.reporter_id] if nc.reporter_id else [],
                                             title=_("Non-conformity %(n)s closed") % {"n": nc.number}))
    return nc


@transaction.atomic
def cancel_nonconformity(*, actor, nc: NonConformity, reason: str) -> NonConformity:
    """F08 — RG06; open actions are cancelled with it."""
    nc = _locked(nc)
    if not manages(actor, nc):
        raise PermissionDenied(perms.MANAGE)
    if not nc.is_open:
        raise InvalidTransition(nc.status, S.CANCELLED)
    nc.cancel_reason = required(reason, "reason", _("Give the reason."))
    nc.status = S.CANCELLED
    save(nc, actor, ["status", "cancel_reason"])
    from .actions import cancel_open_actions
    cancel_open_actions(nc, actor, nc.cancel_reason)
    log(nc, actor, events.NC_CANCELLED, reason=nc.cancel_reason)
    events.emit(events.NC_CANCELLED, **_payload(nc, actor))
    return nc
