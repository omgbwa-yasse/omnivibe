"""Reads: visibility (RG06 included), allowed actions, reports R01–R05."""
from __future__ import annotations

import datetime as dt

from django.db.models import Avg, Q, QuerySet
from django.utils import timezone

from omni.core.activation import is_enabled
from omni.core.permissions import filter_queryset, has_perm

from . import permissions as perms
from . import settings as conf
from .models import Asset, License, Ticket, TicketComment

S = Ticket.Status


def visible_tickets(user) -> QuerySet[Ticket]:
    """Team scope (view right) plus, always, my own tickets and those assigned to me."""
    qs = Ticket.objects.select_related("category", "requester", "assignee", "team", "asset")
    if not user.is_authenticated:
        return qs.none()
    scoped = filter_queryset(qs, user, perms.VIEW, unit_field="team_id")
    return qs.filter(Q(pk__in=scoped.values("pk")) | Q(requester_id=user.pk) | Q(assignee_id=user.pk))


def visible_comments(user, ticket: Ticket) -> QuerySet[TicketComment]:
    """RG06 — internal comments only for agents (handle right or assignee)."""
    qs = ticket.comments.select_related("author")
    if is_agent(user, ticket):
        return qs
    return qs.filter(internal=False)


def visible_assets(user) -> QuerySet[Asset]:
    qs = Asset.objects.select_related("type", "holder", "unit")
    if not user.is_authenticated:
        return qs.none()
    scoped = filter_queryset(qs, user, perms.MANAGE_ASSETS, unit_field="unit_id")
    return qs.filter(Q(pk__in=scoped.values("pk")) | Q(holder_id=user.pk))


def visible_licenses(user) -> QuerySet[License]:
    return filter_queryset(License.objects.select_related("software"), user, perms.MANAGE_LICENSES)


def is_agent(user, ticket: Ticket) -> bool:
    return bool(user.is_authenticated and (
        ticket.assignee_id == user.pk
        or has_perm(user, perms.HANDLE, entity_id=ticket.entity_id, unit_id=ticket.team_id)))


def filter_tickets(qs: QuerySet[Ticket], params, user) -> QuerySet[Ticket]:
    if entity := params.get("entity"):
        qs = qs.filter(entity_id=entity)
    scope = params.get("scope", "all")
    if scope == "mine":
        qs = qs.filter(requester_id=user.pk)
    elif scope == "assigned":
        qs = qs.filter(assignee_id=user.pk)
    elif scope == "unassigned":
        qs = qs.filter(assignee__isnull=True)
    state = params.get("state", "open")
    if state == "open":
        qs = qs.filter(status__in=Ticket.OPEN)
    elif state == "closed":
        qs = qs.exclude(status__in=Ticket.OPEN)
    if status := params.get("status"):
        qs = qs.filter(status__in=status.split(","))
    if priority := params.get("priority"):
        qs = qs.filter(priority__in=priority.split(","))
    if params.get("breached") == "true":
        qs = qs.filter(status__in=Ticket.OPEN, resolution_due__lt=timezone.now())
    if q := (params.get("q") or "").strip():
        qs = qs.filter(Q(number__icontains=q) | Q(title__icontains=q))
    return qs.order_by("resolution_due", "-created_at")


def ticket_allowed_actions(user, t: Ticket) -> list[str]:
    if not user.is_authenticated or not is_enabled("helpdesk", t.entity_id):
        return []
    agent = is_agent(user, t)
    requester = t.requester_id == user.pk
    assign = has_perm(user, perms.ASSIGN, entity_id=t.entity_id, unit_id=t.team_id)
    reopenable = t.status == S.RESOLVED or (
        t.status == S.CLOSED and t.closed_at is not None
        and t.closed_at >= timezone.now() - dt.timedelta(days=conf.reopen_days(t.entity_id)))
    s = t.status
    rules = {
        "assign": s in Ticket.OPEN and assign,
        "start": s in (S.NEW, S.ASSIGNED) and agent,
        "wait": s == S.IN_PROGRESS and agent,
        "resume": s == S.WAITING and agent,
        "resolve": s in (S.IN_PROGRESS, S.WAITING) and agent,
        "close": s == S.RESOLVED and (requester or agent),
        "reopen": reopenable and (requester or agent),
        "cancel": s in Ticket.OPEN and (assign or (requester and s == S.NEW)),
        "comment": s not in (S.CANCELLED,) and (requester or agent),
        "comment_internal": agent and s != S.CANCELLED,
    }
    return [a for a, ok in rules.items() if ok]


# ── Reports ───────────────────────────────────────────────────────────────────────────────
def report_backlog(entity_id: int) -> dict:
    """R01."""
    qs = Ticket.objects.filter(entity_id=entity_id, status__in=Ticket.OPEN)
    out: dict = {"open": qs.count(), "breached": qs.filter(resolution_due__lt=timezone.now()).count(),
                 "unassigned": qs.filter(assignee__isnull=True).count(), "by_status": {}, "by_priority": {}}
    for status, priority in qs.values_list("status", "priority"):
        out["by_status"][status] = out["by_status"].get(status, 0) + 1
        out["by_priority"][priority] = out["by_priority"].get(priority, 0) + 1
    return out


def report_sla(entity_id: int, start: dt.date, end: dt.date) -> dict:
    """R02 compliance, R03 average delays (hours), R05 satisfaction."""
    qs = Ticket.objects.filter(entity_id=entity_id, resolved_at__date__gte=start, resolved_at__date__lte=end)
    n = qs.count()
    on_time = qs.filter(Q(resolution_due__isnull=True) | Q(resolved_at__lte=models_f("resolution_due"))).count()
    resp, res = [], []
    for created, first, resolved in qs.values_list("created_at", "first_response_at", "resolved_at"):
        if first:
            resp.append((first - created).total_seconds() / 3600)
        res.append((resolved - created).total_seconds() / 3600)
    sat = qs.filter(satisfaction__isnull=False).aggregate(a=Avg("satisfaction"))["a"]
    return {"resolved": n, "on_time": on_time, "compliance": round(on_time / n * 100, 1) if n else None,
            "avg_first_response_hours": round(sum(resp) / len(resp), 2) if resp else None,
            "avg_resolution_hours": round(sum(res) / len(res), 2) if res else None,
            "satisfaction": round(float(sat), 2) if sat is not None else None}


def models_f(field: str):
    from django.db.models import F
    return F(field)


def seats_used(lic: License) -> int:
    return lic.seat_assignments.filter(released_on__isnull=True).count()


def report_licenses(entity_id: int) -> list[dict]:
    """R04 — ISO/IEC 19770-1 reconciliation."""
    rows = []
    for lic in License.objects.filter(entity_id=entity_id).select_related("software"):
        used = seats_used(lic)
        site = lic.kind == License.Kind.SITE
        rows.append({"id": str(lic.id), "software": lic.software.name, "kind": lic.kind, "seats": lic.seats,
                     "used": used, "available": None if site else lic.seats - used,
                     "compliant": site or used <= lic.seats, "expires_on": lic.expires_on, "expired": lic.expired})
    return rows
