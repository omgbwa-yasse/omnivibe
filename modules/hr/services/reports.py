"""R01–R10, F17, F22 — reports, frozen register, DSMO, dashboard (docs/02 §6).

Reports receive an employee queryset already restricted to what the user may see (selectors.visible_employees).
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
from collections import Counter
from decimal import Decimal

from django.db import transaction
from django.db.models import Q, QuerySet
from django.utils import timezone

from omni.core import audit
from omni.core.models import Position

from ..models import Contract, Employee, EmployeeDocument, Exit, JobAssignment, RegisterSnapshot
from ..selectors import conditions_on
from ..settings import age_bands, as_decimal, pack_data
from .documents import completeness, missing_required


def _contracts_on(entity_id: int, on: dt.date) -> QuerySet[Contract]:
    """Contracts in force on `on` (terminated ones count until their last day)."""
    return (Contract.objects.filter(entity_id=entity_id, starts_on__lte=on,
                                    status__in=[Contract.Status.ACTIVE, Contract.Status.TERMINATED])
            .filter(Q(ends_on__isnull=True) | Q(ends_on__gte=on)))


def headcount(employees: QuerySet[Employee], entity_id: int, on: dt.date) -> dict:
    """R02 — employees with a contract in force on `on`; FTE = Σ weekly hours / P19."""
    ids = set(employees.values_list("pk", flat=True))
    contracts = [c for c in _contracts_on(entity_id, on).select_related("employee") if c.employee_id in ids]
    ref = as_decimal("fte.weekly_hours", entity_id)
    fte = sum((Decimal(conditions_on(c, on)["weekly_hours"]) / ref for c in contracts), Decimal(0))
    return {"date": on.isoformat(), "headcount": len({c.employee_id for c in contracts}),
            "fte": str(round(fte, 2))}


def average_headcount(employees, entity_id: int, start: dt.date, end: dt.date) -> float:
    """Mean of the month-end headcounts of the period."""
    points, day = [], start
    while day <= end:
        nxt = (day.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
        points.append(headcount(employees, entity_id, min(nxt - dt.timedelta(days=1), end))["headcount"])
        day = nxt
    return sum(points) / len(points) if points else 0.0


def entries_exits(employees, entity_id: int, start: dt.date, end: dt.date) -> dict:
    """R03 — entries (first contract or rehire) and exits of the period, by reason."""
    ids = employees.values("pk")
    hires = Employee.objects.filter(pk__in=ids, movements__kind="hire", movements__status="applied",
                                    movements__effective_on__range=(start, end)).distinct().count()
    exits = Exit.objects.filter(employee_id__in=ids, status=Exit.Status.EFFECTIVE, effective_on__range=(start, end))
    by_reason = Counter(exits.values_list("reason__name", flat=True))
    return {"entries": hires, "exits": exits.count(), "exits_by_reason": dict(by_reason)}


def turnover(employees, entity_id: int, start: dt.date, end: dt.date) -> dict:
    """R04 — ((entries + exits) / 2) / average headcount × 100; departure rate = exits / average × 100."""
    flows = entries_exits(employees, entity_id, start, end)
    avg = average_headcount(employees, entity_id, start, end)
    rate = round(((flows["entries"] + flows["exits"]) / 2) / avg * 100, 1) if avg else 0.0
    departure = round(flows["exits"] / avg * 100, 1) if avg else 0.0
    return {**flows, "average_headcount": round(avg, 1), "turnover_rate": rate, "departure_rate": departure}


def pyramid(employees: QuerySet[Employee], entity_id: int, on: dt.date) -> dict:
    """R05 — headcount by age band (P28) and sex; average seniority in years."""
    bands = age_bands(entity_id)
    labels = [f"< {bands[0]}"] + [f"{a}–{b - 1}" for a, b in zip(bands, bands[1:])] + [f"{bands[-1]}+"] \
        if bands else ["all"]
    table = {label: {"1": 0, "2": 0} for label in labels}
    seniority = []
    for e in employees.filter(status__in=["probation", "active", "suspended"]):
        age = e.age_on(on)
        idx = sum(1 for b in bands if age >= b)
        table[labels[idx]][e.sex] = table[labels[idx]].get(e.sex, 0) + 1
        start = e.seniority_from or e.hired_on
        if start:
            seniority.append((on - start).days / 365.25)
    return {"bands": table, "average_seniority_years": round(sum(seniority) / len(seniority), 1) if seniority else 0}


def deadlines(employees: QuerySet[Employee], horizon_days: int, on: dt.date) -> list[dict]:
    """R06 — fixed terms, probations, suspensions, documents due within the horizon."""
    until = on + dt.timedelta(days=horizon_days)
    ids = employees.values("pk")
    out = []
    for c in Contract.objects.filter(employee_id__in=ids, status=Contract.Status.ACTIVE).select_related("employee"):
        if c.ends_on and on <= c.ends_on <= until:
            out.append({"kind": "contract_end", "date": c.ends_on, "employee": c.employee.full_name,
                        "employee_id": str(c.employee_id), "label": c.number})
        if c.probation_status == "running" and c.probation_end and c.probation_end <= until:
            out.append({"kind": "probation_end", "date": c.probation_end, "employee": c.employee.full_name,
                        "employee_id": str(c.employee_id), "label": c.number})
    for d in EmployeeDocument.objects.filter(employee_id__in=ids, status="valid", expires_on__lte=until) \
            .select_related("employee", "document_type"):
        out.append({"kind": "document", "date": d.expires_on, "employee": d.employee.full_name,
                    "employee_id": str(d.employee_id), "label": d.document_type.name})
    return sorted(({**r, "date": r["date"].isoformat()} for r in out), key=lambda r: r["date"])


def completeness_report(employees: QuerySet[Employee]) -> dict:
    """R08 — average completeness and incomplete files with what is missing."""
    rows = []
    for e in employees.filter(status__in=["probation", "active", "suspended"]).select_related("entity"):
        missing = missing_required(e)
        if missing:
            rows.append({"employee_id": str(e.pk), "employee": e.full_name, "number": e.number,
                         "completeness": completeness(e), "missing": [m["name"] for m in missing]})
    total = employees.filter(status__in=["probation", "active", "suspended"]).count()
    avg = round((sum(r["completeness"] for r in rows) + 100 * (total - len(rows))) / total) if total else 100
    return {"average": avg, "incomplete": rows}


def vacancies(entity_id: int, on: dt.date) -> list[dict]:
    """R09 — active positions of the entity held by nobody in HR (main assignment or interim)."""
    held = set(JobAssignment.objects.filter(entity_id=entity_id, position__isnull=False, starts_on__lte=on)
               .filter(Q(ends_on__isnull=True) | Q(ends_on__gte=on)).values_list("position_id", flat=True))
    out = []
    for p in Position.objects.filter(unit__entity_id=entity_id, is_active=True).select_related("unit"):
        if p.pk in held:
            continue
        last = JobAssignment.objects.filter(position=p, ends_on__lt=on).order_by("-ends_on").first()
        out.append({"position_id": p.pk, "position": p.title, "unit": p.unit.name,
                    "vacant_since": last.ends_on.isoformat() if last else None,
                    "vacant_days": (on - last.ends_on).days if last else None})
    return out


def breakdown(employees: QuerySet[Employee], on: dt.date) -> dict:
    """R10 — sex, nationality, contract type, category of working employees."""
    working = employees.filter(status__in=["probation", "active", "suspended"])
    contracts = Contract.objects.filter(employee__in=working, status=Contract.Status.ACTIVE).select_related(
        "contract_type")
    return {"sex": dict(Counter(working.values_list("sex", flat=True))),
            "nationality": dict(Counter(working.values_list("nationality", flat=True))),
            "contract_type": dict(Counter(c.contract_type.name for c in contracts)),
            "category": dict(Counter(conditions_on(c, on)["category"] or "—" for c in contracts))}


# ── R01 / F17 — staff register ────────────────────────────────────────────────────────────────
def register_rows(entity_id: int) -> list[dict]:
    rows = []
    for e in Employee.objects.filter(entity_id=entity_id).exclude(status="draft").order_by("hired_on", "number") \
            .prefetch_related("contracts__contract_type"):
        contracts = sorted(e.contracts.exclude(status="cancelled").exclude(status="draft"),
                           key=lambda c: c.starts_on)
        rows.append({"number": e.number, "name": e.full_name, "sex": e.sex, "birth_date": e.birth_date.isoformat(),
                     "nationality": e.nationality, "job": e.job.name if e.job else "",
                     "category": contracts[-1].category if contracts else "",
                     "contract_types": ", ".join(dict.fromkeys(c.contract_type.code for c in contracts)),
                     "hired_on": e.hired_on.isoformat() if e.hired_on else "",
                     "left_on": e.left_on.isoformat() if e.left_on else "",
                     "social_security_number": e.social_security_number})
    return rows


@transaction.atomic
def freeze_register(*, actor, entity_id: int) -> RegisterSnapshot:
    """F17 — frozen copy with its SHA-256 digest (verifiable, never changed)."""
    from .common import require
    from .. import permissions as perms
    require(actor, perms.REPORT, entity_id=entity_id)
    rows = register_rows(entity_id)
    payload = json.dumps(rows, ensure_ascii=False, sort_keys=True)
    snap = RegisterSnapshot.objects.create(entity_id=entity_id, as_of=timezone.localdate(), content=rows,
                                           digest=hashlib.sha256(payload.encode()).hexdigest(),
                                           created_by=actor if getattr(actor, "is_authenticated", False) else None)
    audit.log(actor=actor, action="hr.register_frozen", obj=snap, data={"digest": snap.digest, "rows": len(rows)})
    return snap


def verify_register(snapshot: RegisterSnapshot) -> bool:
    payload = json.dumps(snapshot.content, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(payload.encode()).hexdigest() == snapshot.digest


def dsmo(entity_id: int, year: int) -> dict:
    """R07 — movements of the workforce of the year, grouped as the pack asks (category, sex, nationality)."""
    start, end = dt.date(year, 1, 1), dt.date(year, 12, 31)
    data = pack_data(entity_id)
    country = (Employee.objects.filter(entity_id=entity_id).values_list("entity__country", flat=True).first() or "")

    def key(e: Employee, contract: Contract | None) -> tuple:
        nat = "national" if e.nationality.upper() == country.upper() else "foreign"
        return (contract.category if contract else "", e.sex, nat)

    table: dict[tuple, Counter] = {}

    def add(k, col):
        table.setdefault(k, Counter())[col] += 1

    for day, col in ((start, "effectif_debut"), (end, "effectif_fin")):
        for c in _contracts_on(entity_id, day).select_related("employee"):
            add(key(c.employee, c), col)
    for e in Employee.objects.filter(entity_id=entity_id, movements__kind="hire", movements__status="applied",
                                     movements__effective_on__range=(start, end)).distinct():
        add(key(e, e.contracts.order_by("-starts_on").first()), "entrees")
    for ex in Exit.objects.filter(entity_id=entity_id, status="effective", effective_on__range=(start, end)) \
            .select_related("employee", "contract"):
        add(key(ex.employee, ex.contract), "sorties")
    columns = getattr(data, "DSMO_COLUMNS", ["categorie", "sexe", "nationalite", "effectif_debut", "entrees",
                                             "sorties", "effectif_fin"])
    rows = [{"categorie": k[0], "sexe": k[1], "nationalite": k[2], **{c: v.get(c, 0) for c in columns[3:]}}
            for k, v in sorted(table.items())]
    return {"year": year, "columns": columns, "rows": rows}


def dashboard(employees: QuerySet[Employee], entity_id: int, on: dt.date) -> dict:
    """F22 — default dashboard of the HR officer."""
    month_start = on.replace(day=1)
    year_ago = on - dt.timedelta(days=365)
    return {"headcount": headcount(employees, entity_id, on),
            "month": entries_exits(employees, entity_id, month_start, on),
            "turnover_12m": turnover(employees, entity_id, year_ago, on)["turnover_rate"],
            "deadlines_30d": deadlines(employees, 30, on)[:20],
            "incomplete_files": len(completeness_report(employees)["incomplete"]),
            "vacancies": len(vacancies(entity_id, on))}
