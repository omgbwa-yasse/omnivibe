"""F09–F10 — personal data breaches (GDPR art. 33–34)."""
from __future__ import annotations

import datetime as dt

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.activation import ensure_enabled
from omni.core.errors import InvalidTransition
from omni.core.models import Entity
from omni.core.permissions import PermissionDenied, ensure_perm

from .. import events
from .. import permissions as perms
from .. import settings as conf
from ..models import Breach, DataCategory, PrivacyNote, Processing
from ..selectors import is_dpo
from ._common import log, required, save
from .requests import _dpos

B = Breach.Status
NOTIFIABLE = (Breach.Risk.RISK, Breach.Risk.HIGH)


def note(b: Breach, actor, text: str, *, automatic: bool = True) -> PrivacyNote:
    author = actor if getattr(actor, "is_authenticated", False) else None
    return PrivacyNote.objects.create(entity_id=b.entity_id, breach=b, author=author, at=timezone.now(), text=text,
                                      automatic=automatic, created_by=author)


def _link(b) -> str:
    return f"/privacy/breaches/{b.id}"


@transaction.atomic
def declare_breach(*, actor, entity_id: int, title: str, description: str,
                   discovered_at: dt.datetime | None = None) -> Breach:
    """B01 — F09: any employee with privacy.declare; RG10 deadline from the discovery."""
    from omni.core.sequences import next_number
    ensure_enabled("privacy", entity_id)
    ensure_perm(actor, perms.DECLARE, entity_id=entity_id)
    now = timezone.now()
    discovered_at = discovered_at or now
    if discovered_at > now + dt.timedelta(minutes=5):
        raise ValidationError({"discovered_at": [_("The date cannot be in the future.")]})
    entity = Entity.objects.get(pk=entity_id)
    b = Breach.objects.create(
        entity=entity, number=next_number(name="privacy_breach", pattern=conf.get(entity_id, conf.BREACH_PATTERN),
                                          entity=entity, on=timezone.localdate()),
        title=required(title, "title", _("Give a title."))[:200],
        description=required(description, "description", _("Describe what happened.")),
        discovered_at=discovered_at, declared_by=actor,
        notify_deadline=discovered_at + dt.timedelta(hours=conf.notify_hours(entity_id)),
        created_by=actor, updated_by=actor)
    note(b, actor, _("Breach reported."))
    log(b, actor, "privacy.breach_declared")
    events.emit(events.BREACH_DECLARED, **events.payload(
        b, actor, _link(b), recipient_ids=[u for u in _dpos(entity_id) if u != actor.pk],
        title=_("Personal data breach %(n)s reported: assess it before %(d)s") % {
            "n": b.number, "d": timezone.localtime(b.notify_deadline).strftime("%d/%m/%Y %H:%M")}))
    return b


def _lock(b: Breach) -> Breach:
    return Breach.objects.select_for_update().get(pk=b.pk)


def _dpo(actor, b: Breach) -> None:
    if not is_dpo(actor, b.entity_id):
        raise PermissionDenied(perms.MANAGE)
    if b.status == B.CLOSED:
        raise InvalidTransition(b.status, b.status)


@transaction.atomic
def assess_breach(*, actor, breach: Breach, risk: str, nature=(), category_ids=(), subjects_count=None,
                  consequences: str = "", measures: str = "", processing_ids=()) -> Breach:
    """B02."""
    b = _lock(breach)
    _dpo(actor, b)
    if risk not in Breach.Risk.values or risk == Breach.Risk.UNASSESSED:
        raise ValidationError({"risk": [_("Choose the level of risk.")]})
    nature = [n for n in (nature or []) if n]
    if not nature or any(n not in Breach.NATURES for n in nature):
        raise ValidationError({"nature": [_("Choose the nature of the breach.")]})
    cats = list(DataCategory.objects.filter(entity_id=b.entity_id, pk__in=[c for c in category_ids or [] if c]))
    procs = list(Processing.objects.filter(entity_id=b.entity_id, pk__in=[p for p in processing_ids or [] if p]))
    if subjects_count not in (None, ""):
        try:
            subjects_count = int(subjects_count)
        except (TypeError, ValueError):
            raise ValidationError({"subjects_count": [_("Enter a whole number.")]}) from None
        if subjects_count < 0:
            raise ValidationError({"subjects_count": [_("Enter a whole number.")]})
    else:
        subjects_count = None
    b.risk, b.nature, b.subjects_count = risk, nature, subjects_count
    b.consequences, b.measures, b.status = consequences.strip(), measures.strip(), B.ASSESSED
    save(b, actor, ["risk", "nature", "subjects_count", "consequences", "measures", "status"])
    b.data_categories.set(cats)
    b.processings.set(procs)
    note(b, actor, _("Assessed: %(r)s.") % {"r": b.get_risk_display()})
    log(b, actor, "privacy.breach_assessed", risk=risk)
    return b


@transaction.atomic
def notify_authority(*, actor, breach: Breach, notified_at: dt.datetime | None = None, reference: str = "",
                     late_reason: str = "") -> Breach:
    """B03 — RG11: after the deadline, the reasons for the delay are required (art. 33 §1)."""
    b = _lock(breach)
    _dpo(actor, b)
    notified_at = notified_at or timezone.now()
    if notified_at > timezone.now() + dt.timedelta(minutes=5):
        raise ValidationError({"notified_at": [_("The date cannot be in the future.")]})
    late_reason = (late_reason or "").strip()
    if notified_at > b.notify_deadline and not late_reason:
        raise ValidationError({"late_reason": [_("The notification is late: give the reasons for the delay.")]})
    b.authority_notified_at, b.authority_reference, b.late_reason = notified_at, reference.strip()[:100], late_reason
    save(b, actor, ["authority_notified_at", "authority_reference", "late_reason"])
    note(b, actor, _("Supervisory authority notified%(a)s.") % {
        "a": f" ({conf.authority(b.entity_id)})" if conf.authority(b.entity_id) else ""})
    log(b, actor, "privacy.breach_notified", late=bool(late_reason))
    return b


@transaction.atomic
def notify_subjects(*, actor, breach: Breach, notified_at: dt.datetime | None = None, exemption: str = "") -> Breach:
    """B04 — art. 34: communication to data subjects, or the reason it is not needed (art. 34 §3)."""
    b = _lock(breach)
    _dpo(actor, b)
    exemption = (exemption or "").strip()
    if exemption:
        b.subjects_exemption, b.subjects_notified_at = exemption, None
        note(b, actor, _("Data subjects not informed: %(r)s") % {"r": exemption})
    else:
        b.subjects_notified_at, b.subjects_exemption = notified_at or timezone.now(), ""
        note(b, actor, _("Data subjects informed."))
    save(b, actor, ["subjects_notified_at", "subjects_exemption"])
    log(b, actor, "privacy.breach_subjects", exempted=bool(exemption))
    return b


@transaction.atomic
def close_breach(*, actor, breach: Breach) -> Breach:
    """B05 — RG11."""
    b = _lock(breach)
    _dpo(actor, b)
    if b.status != B.ASSESSED:
        raise ValidationError({"risk": [_("Assess the breach before closing it.")]})
    if b.risk in NOTIFIABLE and not b.authority_notified_at:
        raise ValidationError({"authority": [_("Notify the supervisory authority before closing.")]})
    if b.risk == Breach.Risk.HIGH and not (b.subjects_notified_at or b.subjects_exemption):
        raise ValidationError({"subjects": [_("Inform the data subjects, or record why it is not needed.")]})
    b.status, b.closed_at = B.CLOSED, timezone.now()
    save(b, actor, ["status", "closed_at"])
    note(b, actor, _("Closed."))
    log(b, actor, "privacy.breach_closed")
    events.emit(events.BREACH_CLOSED, **events.payload(b, actor, _link(b), risk=b.risk))
    return b


@transaction.atomic
def add_note(*, actor, breach: Breach, text: str) -> PrivacyNote:
    if breach.status == B.CLOSED:
        raise InvalidTransition(breach.status, breach.status)
    if not (is_dpo(actor, breach.entity_id) or breach.declared_by_id == actor.pk):
        raise PermissionDenied(perms.MANAGE)
    return note(breach, actor, required(text, "text", _("Write the note.")), automatic=False)
