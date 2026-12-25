"""F09, F11, F12 — deliveries: creation, changes, proof of delivery (T8), failure, rescheduling, public tracking."""
from __future__ import annotations

import base64
import datetime as dt
import hashlib
import secrets

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.activation import ensure_enabled
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied, entity_members, has_perm
from omni.core.sequences import next_number

from .. import events
from .. import permissions as perms
from .. import settings as conf
from ..models import Delivery, DeliveryEvent, Zone
from ..selectors import is_dispatcher
from ._common import log, required, save
from .vehicles import dec, int_or_none

S = Delivery.Status
SIGNATURE_PREFIX = "data:image/png;base64,"
MAX_SIGNATURE = 280_000
TEXT_FIELDS = {"recipient_name": 200, "recipient_phone": 40, "address": 300, "window": 40, "origin": 80,
               "instructions": 500}


def dispatchers(entity_id: int) -> list[int]:
    return [u.pk for u in entity_members(entity_id) if is_dispatcher(u, entity_id)]


def _dispatcher(actor, entity_id: int) -> None:
    ensure_enabled("fleet", entity_id)
    if not is_dispatcher(actor, entity_id):
        raise PermissionDenied(perms.DISPATCH)


def _in_charge(actor, d: Delivery) -> None:
    """Dispatchers, or the driver of the delivery's round."""
    ensure_enabled("fleet", d.entity_id)
    if is_dispatcher(actor, d.entity_id):
        return
    if d.round_id and d.round.driver.user_id == actor.pk and has_perm(actor, perms.DRIVE, entity_id=d.entity_id):
        return
    raise PermissionDenied(perms.DRIVE)


def note(d: Delivery, actor, text: str, status: str = "") -> None:
    DeliveryEvent.objects.create(entity_id=d.entity_id, delivery=d, actor=actor if actor.is_authenticated else None,
                                 status=status, text=text[:500])


def _apply(d: Delivery, fields: dict) -> list[str]:
    changed = []
    for k, value in fields.items():
        if k in TEXT_FIELDS:
            value = str(value or "").strip()[:TEXT_FIELDS[k]]
            if k in ("recipient_name", "address") and not value:
                raise ValidationError({k: [_("This field is required.")]})
        elif k == "zone_id":
            value = value or None
            if value and not Zone.objects.filter(entity_id=d.entity_id, pk=value, is_active=True).exists():
                raise ValidationError({"zone_id": [_("Choose an active zone.")]})
        elif k == "planned_on":
            if not isinstance(value, dt.date):
                raise ValidationError({"planned_on": [_("Choose the delivery date.")]})
        elif k == "packages":
            value = int_or_none(value, k, minimum=1) or 1
        elif k in ("weight_kg", "volume_m3"):
            value = dec(value, k) or 0
        else:
            continue
        setattr(d, k, value)
        changed.append(k)
    return changed


@transaction.atomic
def create_delivery(*, actor, entity_id: int, planned_on: dt.date | None, recipient_name: str = "",
                    address: str = "", contact_id=None, **fields) -> Delivery:
    """A01 — F09: the contact (module 9) fills the recipient's name, phone and address when left empty."""
    _dispatcher(actor, entity_id)
    contact = None
    if contact_id:
        from modules.contacts.models import Contact
        contact = Contact.objects.filter(entity_id=entity_id, pk=contact_id).first()
        if contact is None:
            raise ValidationError({"contact_id": [_("Unknown contact.")]})
        recipient_name = recipient_name or contact.name
        address = address or ", ".join(p for p in (contact.address, contact.city) if p)
        fields.setdefault("recipient_phone", contact.phone)
    from omni.core.models import Entity
    entity = Entity.objects.get(pk=entity_id)
    d = Delivery(entity=entity, contact=contact, tracking_code=secrets.token_hex(8).upper(), created_by=actor,
                 updated_by=actor)
    _apply(d, {"recipient_name": recipient_name, "address": address, "planned_on": planned_on, **fields})
    d.number = next_number(name="fleet_delivery", pattern=conf.get(entity_id, conf.DELIVERY_PATTERN), entity=entity,
                           on=timezone.localdate(), reset="yearly")
    d.save()
    note(d, actor, _("Delivery created for %(d)s.") % {"d": d.planned_on.isoformat()}, d.status)
    events.emit(events.DELIVERY_CREATED, **events.payload(d, actor, f"/fleet/deliveries/{d.pk}"))
    log(d, actor, "fleet.delivery_created")
    return d


@transaction.atomic
def update_delivery(*, actor, delivery: Delivery, **fields) -> Delivery:
    _dispatcher(actor, delivery.entity_id)
    if delivery.status not in Delivery.EDITABLE:  # RG07
        raise InvalidTransition(delivery.status, "update")
    if "planned_on" in fields and delivery.round_id and fields["planned_on"] != delivery.round.date:
        raise ValidationError({"planned_on": [_("Remove the delivery from its round before changing its date.")]})
    changed = _apply(delivery, fields)
    if delivery.round_id and {"weight_kg", "volume_m3"} & set(changed):
        from .rounds import check_capacity
        check_capacity(delivery.round, extra=delivery)
    if changed:
        save(delivery, actor, changed)
        log(delivery, actor, "fleet.delivery_updated", fields=changed)
    return delivery


@transaction.atomic
def cancel_delivery(*, actor, delivery: Delivery, reason: str) -> Delivery:
    _dispatcher(actor, delivery.entity_id)
    if delivery.status not in (*Delivery.EDITABLE, S.FAILED):
        raise InvalidTransition(delivery.status, S.CANCELLED)
    reason = required(reason, "reason", _("Give the reason."))
    delivery.status, delivery.round = S.CANCELLED, None
    save(delivery, actor, ["status", "round"])
    note(delivery, actor, _("Cancelled: %(r)s") % {"r": reason}, delivery.status)
    log(delivery, actor, "fleet.delivery_cancelled", reason=reason)
    return delivery


@transaction.atomic
def reschedule(*, actor, delivery: Delivery, planned_on: dt.date) -> Delivery:
    """A09 — RG12: a failed delivery goes back to pending while attempts < P05."""
    _dispatcher(actor, delivery.entity_id)
    if delivery.status != S.FAILED:
        raise InvalidTransition(delivery.status, S.PENDING)
    if delivery.attempts >= conf.max_attempts(delivery.entity_id):
        raise ValidationError(_("The maximum number of attempts is reached."))
    if not isinstance(planned_on, dt.date):
        raise ValidationError({"planned_on": [_("Choose the delivery date.")]})
    delivery.status, delivery.planned_on, delivery.round = S.PENDING, planned_on, None
    delivery.failure_reason, delivery.failure_note = "", ""
    save(delivery, actor, ["status", "planned_on", "round", "failure_reason", "failure_note"])
    note(delivery, actor, _("Rescheduled for %(d)s.") % {"d": planned_on.isoformat()}, delivery.status)
    log(delivery, actor, "fleet.delivery_rescheduled", planned_on=planned_on.isoformat())
    return delivery


def proof_digest(d: Delivery) -> str:
    """T8 — SHA-256 of what was signed: number, recipient, receiver, time and signature."""
    raw = "|".join([d.number, d.recipient_name, d.address, d.received_by, d.delivered_at.isoformat(),
                    d.signature_image])
    return hashlib.sha256(raw.encode()).hexdigest()


def _signature(value: str) -> str:
    value = (value or "").strip()
    if not value:
        return ""
    if not value.startswith(SIGNATURE_PREFIX) or len(value) > MAX_SIGNATURE:
        raise ValidationError({"signature": [_("Invalid signature image (PNG, 200 KB max).")]})
    try:
        base64.b64decode(value[len(SIGNATURE_PREFIX):], validate=True)
    except ValueError:
        raise ValidationError({"signature": [_("Invalid signature image (PNG, 200 KB max).")]}) from None
    return value


@transaction.atomic
def deliver(*, actor, delivery: Delivery, received_by: str, signature: str = "", note_text: str = "") -> Delivery:
    """A06 — F11, RG08: the receiver's name, and the signature when P10 requires it."""
    _in_charge(actor, delivery)
    if delivery.status != S.OUT:
        raise InvalidTransition(delivery.status, S.DELIVERED)
    delivery.received_by = required(received_by, "received_by", _("Give the name of the person who receives."))[:120]
    delivery.signature_image = _signature(signature)
    if conf.require_signature(delivery.entity_id) and not delivery.signature_image:
        raise ValidationError({"signature": [_("The recipient's signature is required.")]})
    delivery.status, delivery.delivered_at = S.DELIVERED, timezone.now()
    delivery.attempts += 1
    delivery.proof_hash = proof_digest(delivery)
    save(delivery, actor, ["received_by", "signature_image", "status", "delivered_at", "attempts", "proof_hash"])
    note(delivery, actor, _("Delivered to %(n)s.") % {"n": delivery.received_by} +
         (f" {note_text.strip()[:300]}" if note_text else ""), delivery.status)
    events.emit(events.DELIVERY_DELIVERED, **events.payload(delivery, actor, f"/fleet/deliveries/{delivery.pk}"))
    log(delivery, actor, "fleet.delivery_delivered", signed=bool(delivery.signature_image))
    return delivery


@transaction.atomic
def fail(*, actor, delivery: Delivery, reason: str, note_text: str = "") -> Delivery:
    """A07 — F11: a failure has a reason; N06 to the dispatchers."""
    _in_charge(actor, delivery)
    if delivery.status != S.OUT:
        raise InvalidTransition(delivery.status, S.FAILED)
    if reason not in Delivery.Reason.values:
        raise ValidationError({"reason": [_("Choose the reason.")]})
    if reason == Delivery.Reason.OTHER and not (note_text or "").strip():
        raise ValidationError({"note": [_("Explain what happened.")]})
    delivery.status, delivery.failure_reason = S.FAILED, reason
    delivery.failure_note = (note_text or "").strip()[:300]
    delivery.attempts += 1
    save(delivery, actor, ["status", "failure_reason", "failure_note", "attempts"])
    note(delivery, actor, _("Not delivered: %(r)s.") % {"r": delivery.get_failure_reason_display()} +
         (f" {delivery.failure_note}" if delivery.failure_note else ""), delivery.status)
    final = delivery.attempts >= conf.max_attempts(delivery.entity_id)
    events.emit(events.DELIVERY_FAILED, **events.payload(
        delivery, actor, f"/fleet/deliveries/{delivery.pk}",
        recipient_ids=[u for u in dispatchers(delivery.entity_id) if u != actor.pk], final=final,
        title=_("Delivery %(n)s failed: %(r)s") % {"n": delivery.number, "r": delivery.get_failure_reason_display()}))
    log(delivery, actor, "fleet.delivery_failed", reason=reason, attempts=delivery.attempts)
    return delivery


@transaction.atomic
def add_note(*, actor, delivery: Delivery, text: str) -> DeliveryEvent:
    _in_charge(actor, delivery)
    text = required(text, "text", _("Write the note."))
    note(delivery, actor, text)
    return delivery.events.last()


def track(code: str) -> dict | None:
    """F12 — RG14: number, state and dates only; never the name, address or phone."""
    d = Delivery.objects.filter(tracking_code=str(code or "").upper()[:24]).first()
    if d is None or not conf.tracking_enabled(d.entity_id):
        return None
    return {"number": d.number, "status": d.status, "status_label": d.get_status_display(),
            "planned_on": d.planned_on, "window": d.window, "delivered_at": d.delivered_at,
            "attempts": d.attempts}
