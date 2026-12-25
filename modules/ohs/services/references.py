"""F01, F14 — sites, zones and reference lists (T6: archived, never deleted once used)."""
from __future__ import annotations

import calendar
import datetime as dt

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.translation import gettext as _

from omni.core import audit

from .. import models as m
from .. import permissions as perms
from .common import require

KINDS = {"site": m.Site, "category": m.HazardCategory, "ppe": m.PpeItem, "template": m.InspectionTemplate,
         "permit_type": m.PermitType}


def add_months(day: dt.date, months: int) -> dt.date:
    y, mth = divmod(day.month - 1 + months, 12)
    year, month = day.year + y, mth + 1
    return day.replace(year=year, month=month, day=min(day.day, calendar.monthrange(year, month)[1]))


def _strings(value, field: str) -> list[str]:
    if value in (None, ""):
        return []
    if isinstance(value, str):
        value = [v for v in (x.strip() for x in value.replace("\n", ",").split(",")) if v]
    if not isinstance(value, list) or not all(isinstance(v, str) and v.strip() for v in value):
        raise ValidationError({field: _("Give a list of texts.")})
    return [v.strip() for v in value]


@transaction.atomic
def save_reference(*, actor, entity_id: int, kind: str, code: str, name: str, is_active: bool = True,
                   extra: dict | None = None):
    """RG01 — code unique in the entity; an existing code is updated, never duplicated."""
    require(actor, perms.MANAGE_REFERENCE, entity_id)
    model = KINDS.get(kind)
    if model is None:
        raise ValidationError({"kind": _("Unknown list.")})
    code, name = (code or "").strip().upper(), (name or "").strip()
    if not code or not name:
        raise ValidationError({"code": _("Code and name are required.")})
    extra = extra or {}
    obj = model.objects.filter(entity_id=entity_id, code=code).first() or model(entity_id=entity_id, code=code)
    obj.name, obj.is_active = name, is_active
    if kind == "site":
        obj.address = str(extra.get("address", obj.address) or "")
        if "unit_id" in extra:
            obj.unit_id = extra["unit_id"] or None
        if "manager_id" in extra:
            obj.manager_id = extra["manager_id"] or None
    elif kind == "ppe":
        obj.category = str(extra.get("category", obj.category) or "")
        obj.standard = str(extra.get("standard", obj.standard) or "")
        if "sizes" in extra:
            obj.sizes = _strings(extra["sizes"], "sizes")
        if "renewal_months" in extra:
            obj.renewal_months = _int(extra["renewal_months"], "renewal_months", 0, 240)
    elif kind == "template":
        if "items" in extra:
            labels = _strings(extra["items"], "items")
            if not labels:
                raise ValidationError({"items": _("The checklist is empty.")})
            obj.items = [{"code": f"q{i + 1}", "label": lab} for i, lab in enumerate(labels)]
        elif not obj.items:
            raise ValidationError({"items": _("The checklist is empty.")})
    elif kind == "permit_type":
        if "qualifications" in extra:
            obj.qualifications = [q.upper() for q in _strings(extra["qualifications"], "qualifications")]
        if "checklist" in extra:
            obj.checklist = _strings(extra["checklist"], "checklist")
        if "max_hours" in extra:
            obj.max_hours = _int(extra["max_hours"], "max_hours", 0, 168)
    obj.updated_by = actor if getattr(actor, "pk", None) else None
    obj.save()
    audit.log(actor=actor, action=f"ohs.{kind}_saved", obj=obj, data={"code": code, "active": is_active})
    return obj


@transaction.atomic
def save_zone(*, actor, site: m.Site, code: str, name: str, is_active: bool = True) -> m.Zone:
    require(actor, perms.MANAGE_REFERENCE, site.entity_id)
    code, name = (code or "").strip().upper(), (name or "").strip()
    if not code or not name:
        raise ValidationError({"code": _("Code and name are required.")})
    z = m.Zone.objects.filter(site=site, code=code).first() or m.Zone(entity_id=site.entity_id, site=site, code=code)
    z.name, z.is_active = name, is_active
    z.save()
    return z


def _int(value, field: str, lo: int, hi: int) -> int:
    try:
        n = int(value)
    except (TypeError, ValueError):
        raise ValidationError({field: _("Give a whole number.")}) from None
    if not lo <= n <= hi:
        raise ValidationError({field: _("Out of range.")})
    return n
