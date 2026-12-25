"""F12 — indicators: frequency rate (TF), severity rate (TG), days without lost-time accident, follow-up."""
from __future__ import annotations

import datetime as dt
from decimal import ROUND_HALF_UP, Decimal

from django.db.models import Count, Sum
from django.utils import timezone

from modules.hr import interface as hr

from .. import models as m
from ..settings import as_decimal, as_int

LOST = (m.Incident.Kind.LOST_TIME, m.Incident.Kind.FATAL)


def _q(x: Decimal) -> Decimal:
    return x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def kpis(entity_id: int, year: int | None = None) -> dict:
    """R02 — TF = lost-time accidents × 1 000 000 / hours worked; TG = lost days × 1 000 / hours worked.

    Hours worked = employees at work today × P09 × elapsed months of the year (estimate, documented).
    Commuting accidents are counted apart (not in TF/TG, as most packs do).
    """
    today = timezone.localdate()
    year = year or today.year
    start, end = dt.date(year, 1, 1), min(dt.date(year, 12, 31), today)
    months = Decimal(max(1, end.month if end.year == year else 12))
    qs = m.Incident.objects.filter(entity_id=entity_id, occurred_at__date__gte=start, occurred_at__date__lte=end)
    valid = qs.exclude(status=m.Incident.Status.DISMISSED)
    by_kind = dict(valid.values_list("kind").annotate(n=Count("id")))
    lost_time = valid.filter(kind__in=LOST).count()
    lost_days = m.Victim.objects.filter(incident__in=valid.filter(kind__in=LOST)).aggregate(
        s=Sum("lost_days"))["s"] or 0
    headcount = hr.working_employees(entity_id).count()
    hours = Decimal(headcount) * as_decimal("kpi.monthly_hours", entity_id) * months
    tf = _q(Decimal(lost_time) * Decimal(1_000_000) / hours) if hours else None
    tg = _q(Decimal(lost_days) * Decimal(1_000) / hours) if hours else None
    last = m.Incident.objects.filter(entity_id=entity_id, kind__in=LOST).exclude(
        status=m.Incident.Status.DISMISSED).order_by("-occurred_at").first()
    threshold = as_int("risk.high_threshold", entity_id)
    hazards = list(m.Hazard.objects.filter(entity_id=entity_id, status="active"))
    now = timezone.now()
    return {
        "year": year, "headcount": headcount, "hours": str(_q(hours)), "tf": tf and str(tf), "tg": tg and str(tg),
        "lost_time": lost_time, "lost_days": lost_days, "by_kind": by_kind,
        "near_misses": by_kind.get("near_miss", 0),
        "days_without_accident": (today - timezone.localtime(last.occurred_at).date()).days if last else None,
        "open_incidents": m.Incident.objects.filter(entity_id=entity_id, status__in=(
            "reported", "investigating", "actions")).count(),
        "declarations_pending": m.Incident.objects.filter(entity_id=entity_id, kind__in=m.Incident.DECLARABLE,
                                                          declared_on__isnull=True).exclude(
            status="dismissed").count(),
        "declarations_late": m.Incident.objects.filter(entity_id=entity_id, declared_on__isnull=True,
                                                       declaration_due__lt=now).exclude(status="dismissed").count(),
        "actions_open": m.Action.objects.filter(entity_id=entity_id, status="open").count(),
        "actions_overdue": m.Action.objects.filter(entity_id=entity_id, status="open", due_on__lt=today).count(),
        "hazards": len(hazards),
        "hazards_high": sum(1 for h in hazards if (h.residual_score or h.score) >= threshold),
        "reviews_overdue": sum(1 for h in hazards if h.review_due < today),
        "ppe_due": m.PpeIssue.objects.filter(entity_id=entity_id, status="issued", renew_on__lte=today).count(),
        "permits_active": m.WorkPermit.objects.filter(entity_id=entity_id, status="approved",
                                                      valid_from__lte=now, valid_to__gte=now).count(),
        "inspections_late": m.Inspection.objects.filter(entity_id=entity_id, status="planned",
                                                        planned_on__lt=today).count(),
        "monthly": _monthly(valid, year),
    }


def _monthly(qs, year: int) -> list[dict]:
    rows = {mo: {"month": mo, "incidents": 0, "lost_time": 0, "near_miss": 0} for mo in range(1, 13)}
    for kind, occurred in qs.values_list("kind", "occurred_at"):
        r = rows[timezone.localtime(occurred).month]
        r["incidents"] += 1
        r["lost_time"] += kind in LOST
        r["near_miss"] += kind == "near_miss"
    return list(rows.values())
