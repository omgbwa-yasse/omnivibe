"""Reads of module 118: visibility (RG11), allowed actions (docs/05-etats.md), follow-up list, reports R01–R04."""
from __future__ import annotations

import datetime as dt

from django.db.models import Count, F, Q, QuerySet
from django.utils import timezone

from omni.core.permissions import filter_queryset, has_perm

from . import permissions as perms
from . import settings as conf
from .models import RISK_RANK, Audit, AuditableArea, AuditAction, AuditPlan, Finding

S = Audit.Status
REPORTED = (S.REPORTING, S.ISSUED, S.CLOSED)


def visible_audits(user) -> QuerySet[Audit]:
    """Team and managers see everything; `view` sees issued reports; auditees and action owners see theirs."""
    qs = Audit.objects.select_related("type", "area", "plan", "unit", "lead", "auditee")
    if not user.is_authenticated:
        return qs.none()
    managed = filter_queryset(qs, user, perms.MANAGE, unit_field="unit_id") | \
        filter_queryset(qs, user, perms.ADMIN, unit_field="unit_id")
    viewer = filter_queryset(qs, user, perms.VIEW, unit_field="unit_id").filter(status__in=(S.ISSUED, S.CLOSED))
    personal = Q(lead_id=user.pk) | Q(team=user.pk) | Q(auditee_id=user.pk) | Q(findings__actions__owner_id=user.pk)
    ids = qs.filter(Q(pk__in=managed.values("pk")) | Q(pk__in=viewer.values("pk")) | personal).values("pk")
    return qs.filter(pk__in=ids)


def manages(user, a: Audit) -> bool:
    return has_perm(user, perms.MANAGE, entity_id=a.entity_id, unit_id=a.unit_id) or \
        has_perm(user, perms.ADMIN, entity_id=a.entity_id, unit_id=a.unit_id)


def audits(user, a: Audit) -> bool:
    """Works on the engagement: team member with the audit right, or a manager."""
    return (a.in_team(user) and has_perm(user, perms.AUDIT, entity_id=a.entity_id)) or manages(user, a)


def is_lead(user, a: Audit) -> bool:
    return (a.lead_id == user.pk and has_perm(user, perms.AUDIT, entity_id=a.entity_id)) or manages(user, a)


def is_auditee(user, a: Audit) -> bool:
    return a.auditee_id == user.pk


def sees_working_papers(user, a: Audit) -> bool:
    """RG11 — the work programme and its notes."""
    return audits(user, a)


def sees_findings(user, a: Audit) -> bool:
    return audits(user, a) or a.status in REPORTED


def allowed_actions(user, a: Audit) -> list[str]:
    out: list[str] = []
    mgr, team, lead = manages(user, a), audits(user, a), is_lead(user, a)
    if mgr and a.status in (S.PLANNED, S.FIELDWORK):
        out += ["update", "team", "cancel"]
    if team and a.status == S.PLANNED:
        out.append("start")
    if team and a.status == S.FIELDWORK:
        out.append("check")
    if team and a.status in (S.FIELDWORK, S.REPORTING):
        out += ["finding", "opinion"]
    if lead and a.status == S.FIELDWORK:
        out.append("draft")
    if team and a.status in (S.REPORTING, S.ISSUED):
        out += ["nc", "verify"]
    if (is_auditee(user, a) or mgr) and a.status == S.REPORTING:
        out.append("respond")
    if (is_auditee(user, a) or team) and a.status in (S.REPORTING, S.ISSUED):
        out.append("action")
    if mgr and a.status == S.REPORTING:
        out.append("issue")
    if mgr and a.status == S.ISSUED:
        out.append("close")
    if a.status in Audit.ACTIVE and (team or is_auditee(user, a)):
        out.append("note")
    return out


def visible_actions(user, entity_id: int) -> QuerySet[AuditAction]:
    """F11 — actions of reported audits the user sees, plus their own."""
    audits_qs = visible_audits(user).filter(entity_id=entity_id, status__in=REPORTED)
    return AuditAction.objects.filter(Q(finding__audit__in=audits_qs) | Q(owner_id=user.pk, entity_id=entity_id)) \
        .select_related("finding", "finding__audit", "owner").distinct()


def next_due(area: AuditableArea) -> dt.date | None:
    if not area.last_audit_on:
        return None
    months = area.cycle_months or conf.cycle_months(area.entity_id)
    m = area.last_audit_on.month - 1 + months
    year, month = area.last_audit_on.year + m // 12, m % 12 + 1
    return dt.date(year, month, min(area.last_audit_on.day, 28))


# ---------------------------------------------------------------- reports


def report_plan(entity_id: int, year: int) -> dict:
    """R01 — progress of the plan of the year."""
    plan = AuditPlan.objects.filter(entity_id=entity_id, year=year).first()
    qs = Audit.objects.filter(entity_id=entity_id, plan=plan) if plan else Audit.objects.none()
    by_status = dict(qs.values_list("status").annotate(n=Count("id")))
    planned = qs.exclude(status=S.CANCELLED).count()
    done = sum(by_status.get(s, 0) for s in (S.ISSUED, S.CLOSED))
    return {"year": year, "plan": str(plan.id) if plan else None, "plan_status": plan.status if plan else None,
            "planned": planned, "done": done, "by_status": by_status,
            "completion": round(100 * done / planned, 1) if planned else 0,
            "unplanned": Audit.objects.filter(entity_id=entity_id, plan__isnull=True,
                                              created_at__year=year).count()}


def report_findings(entity_id: int, start: dt.date, end: dt.date) -> dict:
    """R02 — findings of the reports issued in the period."""
    qs = Finding.objects.filter(audit__entity_id=entity_id, audit__issued_on__gte=start, audit__issued_on__lte=end)
    return {"total": qs.count(), "by_severity": dict(qs.values_list("severity").annotate(n=Count("id"))),
            "by_area": [{"area": r["audit__area__code"] or "", "n": r["n"]}
                        for r in qs.values("audit__area__code").annotate(n=Count("id")).order_by("-n")],
            "agreed": qs.filter(agreed=True).count(), "risk_accepted": qs.filter(agreed=False).count()}


def report_actions(entity_id: int, start: dt.date | None = None, end: dt.date | None = None,
                   today: dt.date | None = None) -> dict:
    """R03 — follow-up; on-time rate over actions due in the period."""
    today = today or timezone.localdate()
    qs = AuditAction.objects.filter(entity_id=entity_id)
    A = AuditAction.Status
    open_qs = qs.filter(status=A.OPEN)
    due = qs.filter(due_on__gte=start, due_on__lte=end) if start and end else qs.filter(due_on__lte=today)
    done = due.exclude(status=A.OPEN)
    on_time = done.filter(implemented_on__lte=F("due_on")).count()
    return {"open": open_qs.count(), "overdue": open_qs.filter(due_on__lt=today).count(),
            "implemented": qs.filter(status=A.IMPLEMENTED).count(), "verified": qs.filter(status=A.VERIFIED).count(),
            "due": due.count(), "on_time": on_time,
            "on_time_rate": round(100 * on_time / due.count(), 1) if due.count() else 0}


def report_coverage(entity_id: int, today: dt.date | None = None) -> dict:
    """R04 — the audit universe: next audit due per area, overdue first, then by risk."""
    today = today or timezone.localdate()
    rows = []
    for a in AuditableArea.objects.filter(entity_id=entity_id, is_active=True).select_related("unit"):
        nd = next_due(a)
        rows.append({"id": a.id, "code": a.code, "label": a.label(), "risk": a.risk,
                     "unit": a.unit.name if a.unit_id else None, "last_audit_on": a.last_audit_on, "next_due": nd,
                     "overdue": nd is None or nd < today, "never": a.last_audit_on is None})
    rows.sort(key=lambda r: (not r["overdue"], -RISK_RANK[r["risk"]], r["next_due"] or dt.date.min))
    return {"areas": rows, "total": len(rows), "overdue": sum(r["overdue"] for r in rows),
            "never": sum(r["never"] for r in rows)}
