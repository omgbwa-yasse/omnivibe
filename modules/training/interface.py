"""Public interface of module 129 for the other modules (78 Planning d'équipes, 128 SST).

Plain data only; callers check their own rights.
"""
from __future__ import annotations

import datetime as dt

from django.utils import timezone

from .models import Qualification, QualificationType
from .services.qualifications import valid_on


def has_qualification(employee_id, code: str, on: dt.date | None = None) -> bool:
    """RG08 — valid on the date (obtained ≤ date ≤ expiry, not revoked)."""
    return valid_on(employee_id, code, on or timezone.localdate()).exists()


def qualifications_of(employee_id, on: dt.date | None = None) -> list[dict]:
    on = on or timezone.localdate()
    return [{"code": q.qtype.code, "name": q.qtype.name, "obtained_on": q.obtained_on, "expires_on": q.expires_on,
             "valid": q.status != "revoked" and q.obtained_on <= on and (q.expires_on is None or q.expires_on >= on)}
            for q in Qualification.objects.filter(employee_id=employee_id).select_related("qtype")]


def qualification_type(code: str, entity_id: int | None = None) -> dict | None:
    """D2 — `blocking` tells module 78 whether a missing qualification refuses the assignment."""
    qs = QualificationType.objects.filter(code=code)
    if entity_id is not None:
        qs = qs.filter(entity_id=entity_id)
    t = qs.first()
    return {"code": t.code, "name": t.name, "blocking": t.blocking} if t else None
