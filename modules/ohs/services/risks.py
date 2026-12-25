"""F02–F03 — hazards and risk assessment (document unique, ISO 45001 § 6.1.2)."""
from __future__ import annotations

import datetime as dt

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core import audit

from .. import models as m
from .. import permissions as perms
from ..settings import as_int
from .common import require
from .references import add_months


def _scale(value, field: str, required: bool = True) -> int | None:
    if value in (None, ""):
        if required:
            raise ValidationError({field: _("This field is required.")})
        return None
    try:
        n = int(value)
    except (TypeError, ValueError):
        n = 0
    if not 1 <= n <= 4:                                   # RG02
        raise ValidationError({field: _("Give a level from 1 to 4.")})
    return n


@transaction.atomic
def save_hazard(*, actor, entity_id: int, data: dict, hazard: m.Hazard | None = None) -> m.Hazard:
    """A01 — assess (or reassess) a hazard. RG02 scales 1–4, RG03 review date from P06."""
    require(actor, perms.MANAGE, entity_id)
    h = hazard or m.Hazard(entity_id=entity_id, created_by=actor)
    if h.status == m.Hazard.Status.ARCHIVED:
        raise ValidationError({"status": _("This hazard is archived.")})
    site = data.get("site")
    if site is not None:
        h.site = site
    if not h.site_id or h.site.entity_id != entity_id:
        raise ValidationError({"site_id": _("Unknown value.")})
    zone = data.get("zone")
    if zone is not None and zone.site_id != h.site_id:
        raise ValidationError({"zone_id": _("The zone is not on this site.")})
    h.zone = zone
    if data.get("category") is not None:
        h.category = data["category"]
    if not h.category_id:
        raise ValidationError({"category_id": _("This field is required.")})
    for f in ("activity", "description"):
        if f in data:
            setattr(h, f, str(data[f] or "").strip())
        if not getattr(h, f):
            raise ValidationError({f: _("This field is required.")})
    h.existing_measures = str(data.get("existing_measures", h.existing_measures) or "")
    h.exposed = max(0, int(data.get("exposed", h.exposed) or 0))
    h.severity = _scale(data.get("severity", h.severity), "severity")
    h.probability = _scale(data.get("probability", h.probability), "probability")
    h.residual_severity = _scale(data.get("residual_severity", h.residual_severity), "residual_severity", False)
    h.residual_probability = _scale(data.get("residual_probability", h.residual_probability),
                                    "residual_probability", False)
    if (h.residual_severity is None) != (h.residual_probability is None):
        raise ValidationError({"residual_probability": _("Give both residual levels or none.")})
    h.assessed_on = data.get("assessed_on") or timezone.localdate()
    if h.assessed_on > timezone.localdate():
        raise ValidationError({"assessed_on": _("The date is in the future.")})
    h.review_due = add_months(h.assessed_on, as_int("risk.review_months", entity_id))     # RG03
    h.updated_by = actor if getattr(actor, "pk", None) else None
    h.save()
    audit.log(actor=actor, action="ohs.hazard_assessed", obj=h, data={"score": h.score})
    return h


@transaction.atomic
def archive_hazard(*, actor, hazard: m.Hazard) -> m.Hazard:
    """T6 — a hazard leaves the register by archiving; its history stays."""
    require(actor, perms.MANAGE, hazard.entity_id)
    hazard.status = m.Hazard.Status.ARCHIVED
    hazard.save(update_fields=["status", "updated_at"])
    audit.log(actor=actor, action="ohs.hazard_archived", obj=hazard)
    return hazard


def register(entity_id: int, site_id=None) -> list[dict]:
    """R01 — the document unique: active hazards by site, score, residual score, priority, open actions."""
    threshold = as_int("risk.high_threshold", entity_id)
    today = timezone.localdate()
    qs = m.Hazard.objects.filter(entity_id=entity_id, status="active").select_related("site", "zone", "category")
    if site_id:
        qs = qs.filter(site_id=site_id)
    out = []
    for h in qs.prefetch_related("actions"):
        open_actions = sum(1 for a in h.actions.all() if a.status == "open")
        current = h.residual_score or h.score
        out.append({"id": str(h.id), "site": h.site.name, "site_id": str(h.site_id),
                    "zone": h.zone.name if h.zone_id else "", "category": h.category.name,
                    "activity": h.activity, "description": h.description, "exposed": h.exposed,
                    "severity": h.severity, "probability": h.probability, "score": h.score,
                    "existing_measures": h.existing_measures, "residual_severity": h.residual_severity,
                    "residual_probability": h.residual_probability, "residual_score": h.residual_score,
                    "high": current >= threshold,                                         # RG04
                    "needs_action": current >= threshold and open_actions == 0,
                    "open_actions": open_actions, "assessed_on": h.assessed_on, "review_due": h.review_due,
                    "review_overdue": h.review_due < today})
    return out


def reviews_due(entity_id: int, within: int = 0) -> list[m.Hazard]:
    limit = timezone.localdate() + dt.timedelta(days=within)
    return list(m.Hazard.objects.filter(entity_id=entity_id, status="active", review_due__lte=limit))
