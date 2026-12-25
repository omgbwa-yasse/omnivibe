"""Reads of module 117: visibility (RG02, RG03), allowed actions (docs/05-etats.md), agenda, reports R01–R05."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.db.models import Count, Q, QuerySet, Sum
from django.utils import timezone

from omni.core.permissions import filter_queryset, has_perm

from . import permissions as perms
from .models import Cost, Deadline, Hearing, Kind, Matter

S = Matter.Status
ZERO = Decimal("0")


def visible_matters(user) -> QuerySet[Matter]:
    """RG03 for ordinary matters; RG02 — a confidential matter: owner, team, admin, and its requester."""
    qs = Matter.objects.select_related("type", "owner", "requester", "jurisdiction", "unit")
    if not user.is_authenticated:
        return qs.none()
    scoped = filter_queryset(qs, user, perms.VIEW, unit_field="unit_id") | \
        filter_queryset(qs, user, perms.MANAGE, unit_field="unit_id")
    admin = filter_queryset(qs, user, perms.ADMIN)
    personal = Q(owner_id=user.pk) | Q(members=user.pk) | Q(requester_id=user.pk)
    ids = qs.filter(Q(pk__in=scoped.filter(confidential=False).values("pk")) | Q(pk__in=admin.values("pk"))
                    | personal).values("pk")
    return qs.filter(pk__in=ids)


def is_member(user, m: Matter) -> bool:
    return m.owner_id == user.pk or m.members.filter(pk=user.pk).exists()


def is_admin(user, m: Matter) -> bool:
    return has_perm(user, perms.ADMIN, entity_id=m.entity_id)


def manages(user, m: Matter) -> bool:
    """Head of legal: manage right in scope; a confidential matter also needs admin (RG02)."""
    if m.confidential:
        return is_admin(user, m)
    return has_perm(user, perms.MANAGE, entity_id=m.entity_id, unit_id=m.unit_id) or is_admin(user, m)


def handles(user, m: Matter) -> bool:
    """Works on the matter: owner or team member with the handle right, or a manager."""
    if is_member(user, m) and has_perm(user, perms.HANDLE, entity_id=m.entity_id, unit_id=m.unit_id):
        return True
    return manages(user, m)


def sees_inside(user, m: Matter) -> bool:
    """Amounts, risk, internal notes, parties, costs: everyone but a mere requester."""
    if is_member(user, m) or manages(user, m) or is_admin(user, m):
        return True
    return not m.confidential and has_perm(user, perms.VIEW, entity_id=m.entity_id, unit_id=m.unit_id)


def allowed_actions(user, m: Matter) -> list[str]:
    out: list[str] = []
    mgr, hdl = manages(user, m), handles(user, m)
    can_self_assign = m.status == S.REQUESTED and has_perm(user, perms.HANDLE, entity_id=m.entity_id,
                                                          unit_id=m.unit_id) and not m.confidential
    if (mgr and m.status in (S.REQUESTED, S.OPEN)) or can_self_assign:
        out.append("assign")
    if hdl and m.status in Matter.ACTIVE:
        out += ["update", "note", "party", "hearing", "deadline", "cost", "close"]
        out.append("suspend" if m.status == S.OPEN else "resume")
    if mgr and m.status == S.CLOSED:
        out.append("reopen")
    if mgr and m.status in (S.REQUESTED, S.OPEN):
        out.append("cancel")
    return out


def agenda(user, entity_id: int, *, days: int = 30, today: dt.date | None = None) -> dict:
    """F11 — scheduled hearings and open deadlines within `days`, overdue deadlines first."""
    today = today or timezone.localdate()
    end = today + dt.timedelta(days=days)
    matters = visible_matters(user).filter(entity_id=entity_id).exclude(status=S.CANCELLED)
    start = timezone.make_aware(dt.datetime.combine(today, dt.time.min))
    stop = timezone.make_aware(dt.datetime.combine(end, dt.time.max))
    hearings = Hearing.objects.filter(matter__in=matters, status=Hearing.Status.SCHEDULED,
                                      starts_at__gte=start, starts_at__lte=stop).select_related("matter",
                                                                                                "jurisdiction")
    deadlines = Deadline.objects.filter(matter__in=matters, status=Deadline.Status.OPEN, due_on__lte=end) \
        .select_related("matter", "owner")
    return {"hearings": list(hearings), "deadlines": list(deadlines), "today": today}


def _open(entity_id: int) -> QuerySet[Matter]:
    return Matter.objects.filter(entity_id=entity_id, status__in=Matter.OPEN)


def report_portfolio(entity_id: int) -> dict:
    """R01."""
    qs = _open(entity_id)

    def by(field: str) -> dict:
        return {r[field] or "": r["n"] for r in qs.values(field).annotate(n=Count("pk"))}
    return {"open": qs.count(), "by_kind": by("kind"), "by_status": by("status"), "by_risk": by("risk"),
            "by_owner": [{"owner": f"{r['owner__first_name']} {r['owner__last_name']}".strip()
                          or r["owner__username"] or "—", "count": r["n"]}
                         for r in qs.values("owner__first_name", "owner__last_name", "owner__username")
                         .annotate(n=Count("pk")).order_by("-n")]}


def report_exposure(entity_id: int) -> dict:
    """R02 — open litigation and pre-litigation (IAS 37: provision when probable, disclosure when possible)."""
    qs = _open(entity_id).filter(kind__in=(Kind.LITIGATION, Kind.PRE_LITIGATION))
    rows = {r["risk"]: r for r in qs.values("risk").annotate(n=Count("pk"), claimed=Sum("claimed_amount"),
                                                                provision=Sum("provision_amount"))}
    by_risk = [{"risk": risk.value, "count": rows.get(risk.value, {}).get("n", 0),
                "claimed": rows.get(risk.value, {}).get("claimed") or ZERO,
                "provision": rows.get(risk.value, {}).get("provision") or ZERO} for risk in Matter.Risk]
    return {"count": qs.count(), "claimed": sum((r["claimed"] for r in by_risk), ZERO),
            "provision": sum((r["provision"] for r in by_risk), ZERO), "by_risk": by_risk,
            "contingent": next(r["claimed"] for r in by_risk if r["risk"] == "possible")}


def report_costs(entity_id: int, start: dt.date, end: dt.date) -> dict:
    """R03."""
    qs = Cost.objects.filter(entity_id=entity_id, spent_on__gte=start, spent_on__lte=end)
    return {"total": qs.aggregate(s=Sum("amount"))["s"] or ZERO,
            "unpaid": qs.filter(paid=False).aggregate(s=Sum("amount"))["s"] or ZERO,
            "by_kind": [{"kind": r["kind"], "amount": r["s"]}
                        for r in qs.values("kind").annotate(s=Sum("amount")).order_by("-s")],
            "by_supplier": [{"supplier": r["supplier__name"] or "—", "amount": r["s"]}
                            for r in qs.values("supplier__name").annotate(s=Sum("amount")).order_by("-s")[:20]]}


def report_agenda(entity_id: int, today: dt.date | None = None) -> dict:
    """R04."""
    today = today or timezone.localdate()
    open_deadlines = Deadline.objects.filter(entity_id=entity_id, status=Deadline.Status.OPEN)
    start = timezone.make_aware(dt.datetime.combine(today, dt.time.min))
    return {"overdue": open_deadlines.filter(due_on__lt=today).count(),
            "next_30_days": open_deadlines.filter(due_on__gte=today,
                                                  due_on__lte=today + dt.timedelta(days=30)).count(),
            "hearings_30_days": Hearing.objects.filter(entity_id=entity_id, status=Hearing.Status.SCHEDULED,
                                                       starts_at__gte=start,
                                                       starts_at__lt=start + dt.timedelta(days=31)).count()}


def report_outcomes(entity_id: int, start: dt.date, end: dt.date) -> dict:
    """R05 — success rate of closed litigation (won + settled), average answer time for advice."""
    closed = Matter.objects.filter(entity_id=entity_id, status=S.CLOSED, closed_at__date__gte=start,
                                   closed_at__date__lte=end)
    lit = closed.filter(kind=Kind.LITIGATION)
    favourable = lit.filter(outcome__in=(Matter.Outcome.WON, Matter.Outcome.SETTLED)).count()
    advice = [(m.closed_at - m.created_at).total_seconds() / 86400 for m in closed.filter(kind=Kind.ADVICE)]
    return {"closed": closed.count(),
            "by_outcome": {r["outcome"]: r["n"] for r in closed.values("outcome").annotate(n=Count("pk"))},
            "success_rate": round(favourable / lit.count() * 100, 1) if lit.count() else None,
            "avg_advice_days": round(sum(advice) / len(advice), 1) if advice else None}
