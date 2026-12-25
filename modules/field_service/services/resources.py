"""A13 — sites, technicians, intervention types (F01, F02, F03)."""
from __future__ import annotations

from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.translation import gettext as _

from omni.core.activation import ensure_enabled
from omni.core.models import Unit
from omni.core.permissions import ensure_perm, entity_members, has_perm

from .. import permissions as perms
from .. import settings as conf
from ..models import ServiceSite, ServiceType, Technician
from ._common import log, required, save

SITE_FIELDS = ("name", "address", "city", "latitude", "longitude", "access_notes", "phone", "is_active")
CHECK_KINDS = ("bool", "text", "number")


def _coord(value, field: str, bound: int) -> Decimal | None:
    if value in (None, ""):
        return None
    try:
        d = Decimal(str(value)).quantize(Decimal("0.000001"))
    except InvalidOperation:
        raise ValidationError({field: [_("Enter a number.")]}) from None
    if abs(d) > bound:
        raise ValidationError({field: [_("Out of range.")]})
    return d


def _clean_site(data: dict) -> dict:
    out = {k: data[k] for k in SITE_FIELDS if k in data}
    if "name" in out:
        out["name"] = required(out["name"], "name", _("The site needs a name."))
    for f, bound in (("latitude", 90), ("longitude", 180)):
        if f in out:
            out[f] = _coord(out[f], f, bound)
    return out


def _customer(entity_id: int, customer_id):
    from modules.contacts.models import Contact
    c = Contact.objects.filter(pk=customer_id, entity_id=entity_id, archived_at__isnull=True).first()
    if c is None:
        raise ValidationError({"customer_id": [_("Choose an active contact of the entity.")]})
    return c


@transaction.atomic
def create_site(*, actor, entity_id: int, customer_id, system: bool = False, **data) -> ServiceSite:
    """F01. `system=True`: created on the fly by a request (the requester may not manage sites)."""
    ensure_enabled("field_service", entity_id)
    if not system and not has_perm(actor, perms.REQUEST, entity_id=entity_id):
        ensure_perm(actor, perms.MANAGE, entity_id=entity_id)
    customer = _customer(entity_id, customer_id)
    fields = _clean_site(data)
    if not fields.get("name"):
        fields["name"] = customer.name
    site = ServiceSite.objects.create(entity_id=entity_id, customer=customer, created_by=actor, updated_by=actor,
                                      **fields)
    log(site, actor, "field_service.site_created", name=site.name)
    return site


@transaction.atomic
def update_site(*, actor, site: ServiceSite, changes: dict) -> ServiceSite:
    ensure_perm(actor, perms.MANAGE, entity_id=site.entity_id)
    fields = _clean_site(changes)
    for k, v in fields.items():
        setattr(site, k, v)
    if fields:
        save(site, actor, list(fields))
        log(site, actor, "field_service.site_updated", fields=sorted(fields))
    return site


def _skills(value) -> list[str]:
    if isinstance(value, str):
        value = value.split(",")
    return sorted({str(s).strip().lower() for s in (value or []) if str(s).strip()})


@transaction.atomic
def save_technician(*, actor, entity_id: int, user_id: int, skills=None, unit_id=None, color: str = "",
                    is_active: bool = True) -> Technician:
    """F03 — declare or update a technician (one per user and entity)."""
    ensure_perm(actor, perms.MANAGE, entity_id=entity_id)
    if user_id not in {u.pk for u in entity_members(entity_id)}:
        raise ValidationError({"user_id": [_("Choose a member of the entity.")]})
    unit = None
    if unit_id:
        unit = Unit.objects.filter(pk=unit_id, entity_id=entity_id).first()
        if unit is None:
            raise ValidationError({"unit_id": [_("Unknown unit.")]})
    if color and not (len(color) == 7 and color.startswith("#")):
        raise ValidationError({"color": [_("Use a colour like #2563eb.")]})
    tech, created = Technician.objects.get_or_create(entity_id=entity_id, user_id=user_id,
                                                     defaults={"created_by": actor})
    tech.skills, tech.unit, tech.is_active = _skills(skills), unit, bool(is_active)
    tech.color = color or tech.color or "#2563eb"
    save(tech, actor, ["skills", "unit", "is_active", "color"])
    log(tech, actor, "field_service.technician_saved", user_id=user_id, created=created)
    return tech


def clean_checklist(items) -> list[dict]:
    """D03 — [{key, label, kind, required}]; keys unique."""
    if not isinstance(items, list):
        raise ValidationError({"checklist": [_("Give a list of points.")]})
    out, keys = [], set()
    for n, it in enumerate(items, start=1):
        if not isinstance(it, dict) or not str(it.get("label", "")).strip():
            raise ValidationError({"checklist": [_("Point %(n)s has no label.") % {"n": n}]})
        key = str(it.get("key") or f"p{n}").strip()
        kind = it.get("kind", "bool")
        if key in keys or kind not in CHECK_KINDS:
            raise ValidationError({"checklist": [_("Point %(n)s: duplicate key or unknown kind.") % {"n": n}]})
        keys.add(key)
        out.append({"key": key, "label": str(it["label"]).strip(), "kind": kind, "required": bool(it.get("required"))})
    return out


@transaction.atomic
def save_type(*, actor, entity_id: int, code: str, labels: dict, prefix: str, kind: str = ServiceType.Kind.CORRECTIVE,
              duration_minutes=None, skill: str = "", requires_signature=None, checklist=None,
              is_active: bool = True, hourly_rate=None) -> ServiceType:
    """F02 — create or update a type (by code)."""
    ensure_perm(actor, perms.MANAGE, entity_id=entity_id)
    code = required(code, "code", _("Give a code."))
    prefix = required(prefix, "prefix", _("Give a prefix.")).upper()
    if not prefix.isalnum() or len(prefix) > 6:
        raise ValidationError({"prefix": [_("Up to 6 letters or digits.")]})
    if kind not in ServiceType.Kind.values:
        raise ValidationError({"kind": [_("Unknown kind.")]})
    if duration_minutes not in (None, "") and not 5 <= int(duration_minutes) <= 1440:
        raise ValidationError({"duration_minutes": [_("Between 5 and 1440 minutes.")]})
    if not any(str(v).strip() for v in (labels or {}).values()):
        raise ValidationError({"labels": [_("Give a label.")]})
    t, _created = ServiceType.objects.get_or_create(entity_id=entity_id, code=code, defaults={"labels": labels,
                                                                                            "prefix": prefix})
    t.labels, t.prefix, t.kind, t.skill, t.is_active = labels, prefix, kind, (skill or "").strip().lower(), is_active
    t.duration_minutes = int(duration_minutes) if duration_minutes not in (None, "") else None
    t.requires_signature = conf.signature_default(entity_id) if requires_signature is None else bool(requires_signature)
    t.checklist = clean_checklist(checklist if checklist is not None else t.checklist)
    if hourly_rate is not None:   # add-on field_service_billing
        try:
            t.hourly_rate = Decimal(str(hourly_rate)) if str(hourly_rate).strip() else None
        except InvalidOperation:
            raise ValidationError({"hourly_rate": [_("Give an amount.")]}) from None
        if t.hourly_rate is not None and t.hourly_rate < 0:
            raise ValidationError({"hourly_rate": [_("Give an amount.")]})
    t.save()
    log(t, actor, "field_service.type_saved", code=code)
    return t
