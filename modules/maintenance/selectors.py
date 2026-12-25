"""Reads: visibility, filters, allowed actions, costs and reports R01–R06 (docs/02 § 2.6)."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.db.models import Q, QuerySet, Sum
from django.utils import timezone

from omni.core.activation import is_enabled
from omni.core.permissions import filter_queryset, has_perm

from . import permissions as perms
from .models import Equipment, LaborEntry, MaintenancePlan, MaintenanceRequest, PartUsage, Site, WorkOrder

WO = WorkOrder.Status


# ── Visibility ────────────────────────────────────────────────────────────────────────────
def visible_sites(user) -> QuerySet[Site]:
    return filter_queryset(Site.objects.select_related("unit"), user, perms.VIEW, unit_field="unit_id")


def visible_equipment(user) -> QuerySet[Equipment]:
    return filter_queryset(Equipment.objects.select_related("type", "site", "location", "parent"), user, perms.VIEW,
                           unit_field="site__unit_id")


def visible_work_orders(user) -> QuerySet[WorkOrder]:
    """Rights scope (unit of the team, or of the equipment's site) plus my own orders."""
    qs = WorkOrder.objects.select_related("equipment", "technician", "unit", "plan")
    scoped = filter_queryset(qs, user, perms.VIEW, unit_field="unit_id")
    by_site = filter_queryset(qs, user, perms.VIEW, unit_field="equipment__site__unit_id")
    if not user.is_authenticated:
        return scoped
    return qs.filter(Q(pk__in=scoped.values("pk")) | Q(pk__in=by_site.values("pk")) | Q(technician_id=user.pk)
                     | Q(created_by_id=user.pk))


def visible_requests(user) -> QuerySet[MaintenanceRequest]:
    qs = MaintenanceRequest.objects.select_related("equipment", "work_order", "created_by")
    scoped = filter_queryset(qs, user, perms.VIEW, unit_field="equipment__site__unit_id")
    if not user.is_authenticated:
        return scoped
    return qs.filter(Q(pk__in=scoped.values("pk")) | Q(created_by_id=user.pk))


def visible_plans(user) -> QuerySet[MaintenancePlan]:
    return filter_queryset(MaintenancePlan.objects.select_related("equipment", "meter", "task_list"), user,
                           perms.VIEW, unit_field="equipment__site__unit_id")


# ── Filters ───────────────────────────────────────────────────────────────────────────────
def filter_work_orders(qs: QuerySet[WorkOrder], params, user) -> QuerySet[WorkOrder]:
    if entity := params.get("entity"):
        qs = qs.filter(entity_id=entity)
    state = params.get("state", "open")
    if state == "open":
        qs = qs.filter(status__in=WorkOrder.OPEN)
    elif state == "closed":
        qs = qs.exclude(status__in=WorkOrder.OPEN)
    if status := params.get("status"):
        qs = qs.filter(status__in=status.split(","))
    if kind := params.get("kind"):
        qs = qs.filter(kind__in=kind.split(","))
    if params.get("scope") == "mine":
        qs = qs.filter(technician_id=user.pk)
    if equipment := params.get("equipment"):
        qs = qs.filter(equipment_id=equipment)
    if params.get("overdue") == "true":
        qs = qs.filter(status__in=WorkOrder.OPEN, due_on__lt=timezone.localdate())
    if q := (params.get("q") or "").strip():
        qs = qs.filter(Q(number__icontains=q) | Q(title__icontains=q) | Q(equipment__code__icontains=q))
    return qs.order_by("due_on", "-created_at")


def filter_equipment(qs: QuerySet[Equipment], params) -> QuerySet[Equipment]:
    if entity := params.get("entity"):
        qs = qs.filter(entity_id=entity)
    for field in ("site", "type", "status", "criticality", "location", "parent"):
        if v := params.get(field):
            qs = qs.filter(**{f"{field}__in" if field in ("status", "criticality") else f"{field}_id": (
                v.split(",") if field in ("status", "criticality") else v)})
    if params.get("include_scrapped") != "true" and not params.get("status"):
        qs = qs.exclude(status=Equipment.Status.SCRAPPED)
    if q := (params.get("q") or "").strip():
        qs = qs.filter(Q(code__icontains=q) | Q(name__icontains=q) | Q(serial_number__icontains=q))
    return qs


# ── Allowed actions (same rules as the services) ─────────────────────────────────────────
def _unit_of(wo: WorkOrder) -> int | None:
    return wo.unit_id or (wo.equipment.site.unit_id if wo.equipment_id else None)


def wo_allowed_actions(user, wo: WorkOrder) -> list[str]:
    if not is_enabled("maintenance", wo.entity_id) or not user.is_authenticated:
        return []
    unit = _unit_of(wo)

    def perm(p: str) -> bool:
        return has_perm(user, p, entity_id=wo.entity_id, unit_id=unit)

    plan, validate = perm(perms.PLAN), perm(perms.VALIDATE)
    execute = perm(perms.EXECUTE) or wo.technician_id == user.pk
    s = wo.status
    rules = {
        "update": s in (WO.DRAFT, WO.PLANNED, WO.IN_PROGRESS, WO.ON_HOLD) and plan,
        "plan": s in (WO.DRAFT, WO.PLANNED) and plan,
        "start": s == WO.PLANNED and execute,
        "hold": s == WO.IN_PROGRESS and execute,
        "resume": s == WO.ON_HOLD and execute,
        "record": s == WO.IN_PROGRESS and execute,
        "complete": s == WO.IN_PROGRESS and execute,
        "validate": s == WO.DONE and validate and not _worked_on(user, wo),
        "reopen": s == WO.DONE and validate,
        "cancel": s in (WO.DRAFT, WO.PLANNED, WO.ON_HOLD) and plan,
    }
    return [a for a, ok in rules.items() if ok]


def _worked_on(user, wo: WorkOrder) -> bool:
    """RG15 — separation of duties: whoever logged time on the order cannot validate it."""
    return wo.technician_id == user.pk or wo.labor.filter(technician_id=user.pk).exists()


def request_allowed_actions(user, req: MaintenanceRequest) -> list[str]:
    if req.status != MaintenanceRequest.Status.NEW or not user.is_authenticated:
        return []
    unit = req.equipment.site.unit_id if req.equipment_id else None
    return ["accept", "reject"] if has_perm(user, perms.TRIAGE, entity_id=req.entity_id, unit_id=unit) else []


# ── Costs (RG10) ──────────────────────────────────────────────────────────────────────────
def wo_costs(wo: WorkOrder) -> dict[str, Decimal]:
    labor = sum((e.cost for e in wo.labor.all()), Decimal("0.00"))
    parts = sum((u.cost for u in wo.part_usages.all()), Decimal("0.00"))
    external = wo.external_cost or Decimal("0.00")
    return {"labor": labor, "parts": parts, "external": external, "total": labor + parts + external}


# ── Reports R01–R06 ───────────────────────────────────────────────────────────────────────
def backlog(entity_id: int) -> dict:
    """R01 — open orders by status and priority, overdue count."""
    qs = WorkOrder.objects.filter(entity_id=entity_id, status__in=WorkOrder.OPEN)
    by_status: dict[str, int] = {}
    by_priority: dict[str, int] = {}
    for status, priority in qs.values_list("status", "priority"):
        by_status[status] = by_status.get(status, 0) + 1
        by_priority[priority] = by_priority.get(priority, 0) + 1
    return {"open": qs.count(), "overdue": qs.filter(due_on__lt=timezone.localdate()).count(),
            "by_status": by_status, "by_priority": by_priority}


def reliability(entity_id: int, start: dt.date, end: dt.date, equipment_id=None) -> list[dict]:
    """R02 MTBF, R03 MTTR, R06 availability per equipment, on corrective orders finished in the period."""
    hours = Decimal((end - start).days + 1) * 24
    qs = WorkOrder.objects.filter(entity_id=entity_id, kind=WorkOrder.Kind.CORRECTIVE, status__in=WorkOrder.CLOSED_DONE,
                                  finished_at__date__gte=start, finished_at__date__lte=end,
                                  equipment__isnull=False)
    if equipment_id:
        qs = qs.filter(equipment_id=equipment_id)
    rows: dict = {}
    for eq_id, code, name, downtime in qs.values_list("equipment_id", "equipment__code", "equipment__name",
                                                       "downtime_minutes"):
        r = rows.setdefault(eq_id, {"equipment_id": str(eq_id), "code": code, "name": name, "failures": 0,
                                    "downtime_hours": Decimal(0)})
        r["failures"] += 1
        r["downtime_hours"] += Decimal(downtime or 0) / 60
    out = []
    for r in rows.values():
        up = hours - r["downtime_hours"]
        r["mtbf_hours"] = (up / r["failures"]).quantize(Decimal("0.1"))
        r["mttr_hours"] = (r["downtime_hours"] / r["failures"]).quantize(Decimal("0.01"))
        r["availability"] = (up / hours * 100).quantize(Decimal("0.01"))
        r["downtime_hours"] = r["downtime_hours"].quantize(Decimal("0.01"))
        out.append(r)
    return sorted(out, key=lambda r: r["availability"])


def preventive_ratio(entity_id: int, start: dt.date, end: dt.date) -> dict:
    """R04 — share of planned work and on-time preventive."""
    closed = WorkOrder.objects.filter(entity_id=entity_id, status__in=WorkOrder.CLOSED_DONE,
                                      finished_at__date__gte=start, finished_at__date__lte=end)
    total = closed.count()
    planned = closed.filter(kind__in=[WorkOrder.Kind.PREVENTIVE, WorkOrder.Kind.REGULATORY])
    on_time = sum(1 for f, d in planned.values_list("finished_at", "due_on") if d is None or f.date() <= d)
    n = planned.count()
    return {"closed": total, "planned": n, "preventive_ratio": round(n / total * 100, 1) if total else None,
            "on_time_ratio": round(on_time / n * 100, 1) if n else None}


def costs_by_equipment(entity_id: int, start: dt.date, end: dt.date) -> list[dict]:
    """R05 — RG10 summed over orders finished in the period."""
    base = {"work_order__entity_id": entity_id, "work_order__status__in": WorkOrder.CLOSED_DONE,
            "work_order__finished_at__date__gte": start, "work_order__finished_at__date__lte": end}
    rows: dict = {}

    def row(eq_id, code, name):
        return rows.setdefault(eq_id, {"equipment_id": str(eq_id) if eq_id else None, "code": code or "",
                                       "name": name or "", "labor": Decimal(0), "parts": Decimal(0),
                                       "external": Decimal(0)})

    for e in LaborEntry.objects.filter(**base).select_related("work_order__equipment"):
        eq = e.work_order.equipment
        row(e.work_order.equipment_id, eq and eq.code, eq and eq.name)["labor"] += e.cost
    for u in PartUsage.objects.filter(**base).select_related("work_order__equipment"):
        eq = u.work_order.equipment
        row(u.work_order.equipment_id, eq and eq.code, eq and eq.name)["parts"] += u.cost
    ext = (WorkOrder.objects.filter(entity_id=entity_id, status__in=WorkOrder.CLOSED_DONE,
                                    finished_at__date__gte=start, finished_at__date__lte=end)
           .values("equipment_id", "equipment__code", "equipment__name").annotate(total=Sum("external_cost")))
    for x in ext:
        if x["total"]:
            row(x["equipment_id"], x["equipment__code"], x["equipment__name"])["external"] += x["total"]
    for r in rows.values():
        r["total"] = r["labor"] + r["parts"] + r["external"]
    return sorted(rows.values(), key=lambda r: -r["total"])
