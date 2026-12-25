"""Work programme and findings (F06, F07, F13)."""
from __future__ import annotations

from django.apps import apps
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.activation import is_enabled
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied

from .. import permissions as perms
from ..models import Audit, ChecklistItem, Finding
from ..selectors import audits
from ._common import log, required, save
from .audits import note

S = Audit.Status
FINDING_FIELDS = ("title", "condition", "criteria", "cause", "effect", "severity", "recommendation", "test_item_id")


def _work(actor, a: Audit, states: tuple) -> None:
    if not audits(actor, a):
        raise PermissionDenied(perms.AUDIT)
    if a.status not in states:
        raise InvalidTransition(a.status, a.status)


@transaction.atomic
def add_check(*, actor, audit: Audit, question: str, reference: str = "") -> ChecklistItem:
    """A06 — F06."""
    _work(actor, audit, (S.FIELDWORK,))
    last = audit.checks.order_by("-order").values_list("order", flat=True).first() or 0
    c = ChecklistItem.objects.create(entity_id=audit.entity_id, audit=audit, order=last + 1,
                                     question=required(question, "question", _("Write the test."))[:500],
                                     reference=(reference or "").strip()[:120], created_by=actor, updated_by=actor)
    log(audit, actor, "internal_audit.check_added")
    return c


@transaction.atomic
def record_check(*, actor, check: ChecklistItem, result: str, notes: str = "") -> ChecklistItem:
    """A06 — F06: result of a test (working paper, RG11)."""
    c = ChecklistItem.objects.select_for_update().select_related("audit").get(pk=check.pk)
    _work(actor, c.audit, (S.FIELDWORK,))
    if result not in ChecklistItem.Result.values:
        raise ValidationError({"result": [_("Unknown result.")]})
    c.result, c.notes = result, (notes or "").strip()
    c.tested_by, c.tested_at = actor, timezone.now()
    save(c, actor, ["result", "notes", "tested_by", "tested_at"])
    return c


def _check(audit: Audit, check_id):
    if not check_id:
        return None
    c = audit.checks.filter(pk=check_id).first()
    if c is None:
        raise ValidationError({"check_id": [_("Unknown test.")]})
    return c


def _validate(f: Finding) -> None:
    if f.severity not in Finding.Severity.values:
        raise ValidationError({"severity": [_("Unknown severity.")]})
    if f.severity in Finding.RATED and not f.recommendation.strip():
        raise ValidationError({"recommendation": [_("A major or minor finding needs a recommendation.")]})


@transaction.atomic
def add_finding(*, actor, audit: Audit, title: str, severity: str = Finding.Severity.MINOR, condition: str = "",
                criteria: str = "", cause: str = "", effect: str = "", recommendation: str = "",
                check_id=None) -> Finding:
    """A07 — F07; RG06."""
    a = Audit.objects.select_for_update().get(pk=audit.pk)
    _work(actor, a, (S.FIELDWORK, S.REPORTING))
    n = a.findings.count() + 1
    while a.findings.filter(ref=f"F{n}").exists():
        n += 1
    f = Finding(entity_id=a.entity_id, audit=a, ref=f"F{n}", title=required(title, "title", _("Give a title.")),
                severity=severity, condition=condition.strip(), criteria=criteria.strip(), cause=cause.strip(),
                effect=effect.strip(), recommendation=recommendation.strip(), test_item=_check(a, check_id),
                created_by=actor, updated_by=actor)
    _validate(f)
    f.save()
    note(a, actor, _("Finding %(r)s: %(t)s") % {"r": f.ref, "t": f.title})
    log(a, actor, "internal_audit.finding_added", ref=f.ref, severity=severity)
    return f


@transaction.atomic
def update_finding(*, actor, finding: Finding, **fields) -> Finding:
    f = Finding.objects.select_for_update().select_related("audit").get(pk=finding.pk)
    _work(actor, f.audit, (S.FIELDWORK, S.REPORTING))
    changed = []
    for k, v in fields.items():
        if k not in FINDING_FIELDS:
            continue
        if k == "test_item_id":
            v = _check(f.audit, v).pk if v else None
        elif k == "title":
            v = required(v, "title", _("Give a title."))
        else:
            v = (v or "").strip()
        if getattr(f, k) != v:
            setattr(f, k, v)
            changed.append(k.removesuffix("_id"))
    _validate(f)
    if changed:
        save(f, actor, changed)
        log(f.audit, actor, "internal_audit.finding_updated", ref=f.ref, fields=changed)
    return f


@transaction.atomic
def raise_nonconformity(*, actor, finding: Finding) -> Finding:
    """A13 — F13: opens a nonconformity in module 38 through its public interface."""
    f = Finding.objects.select_for_update().select_related("audit").get(pk=finding.pk)
    a = f.audit
    _work(actor, a, (S.REPORTING, S.ISSUED))
    if f.severity not in Finding.RATED:
        raise ValidationError({"severity": [_("Only a major or minor finding becomes a nonconformity.")]})
    if f.nc_reference:
        raise ValidationError({"nc_reference": [_("A nonconformity already exists: %(n)s.") % {"n": f.nc_reference}]})
    if not apps.is_installed("modules.quality") or not is_enabled("quality", a.entity_id):
        raise ValidationError({"quality": [_("The Quality module is not enabled.")]})
    from modules.quality.services.nonconformities import create_nonconformity
    nc = create_nonconformity(
        actor=actor, entity_id=a.entity_id, title=f"{a.number} {f.ref} — {f.title}"[:200], source="audit",
        description="\n\n".join(x for x in (f.condition, f.criteria, f.cause, f.effect) if x),
        severity=f.severity, detected_on=a.drafted_on or timezone.localdate(),
        source_ref=f"internal_audit.finding:{f.id}")
    f.nc_reference = nc.number
    save(f, actor, ["nc_reference"])
    note(a, actor, _("Nonconformity %(n)s opened for %(r)s.") % {"n": nc.number, "r": f.ref})
    log(a, actor, "internal_audit.nc_raised", ref=f.ref, nc=nc.number)
    return f
