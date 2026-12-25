"""R01–R08 (docs/02-fonctionnalites.md § 2.6). Each report returns `{columns, rows}` (exportable as CSV)."""
from __future__ import annotations

import datetime as dt
from collections import defaultdict
from decimal import Decimal

from django.db.models import Count, Sum
from django.utils import timezone

from modules.hr import interface as hr

from ..models import (
    Enrollment,
    Evaluation,
    JobSkillRequirement,
    Qualification,
    Session,
    SessionCost,
    TrainingPlan,
)
from ..settings import as_bool
from .skills import qualifications_missing

ZERO = Decimal(0)


def _r(columns, rows):
    return {"columns": columns, "rows": rows}


def _closed(entity_id: int, start: dt.date, end: dt.date):
    return Enrollment.objects.filter(entity_id=entity_id, session__status="closed", session__ends_on__gte=start,
                                     session__ends_on__lte=end)


def plan(entity_id: int, year: int, **_kw) -> dict:
    """R01 — planned / committed / carried out per plan line."""
    p = TrainingPlan.objects.filter(entity_id=entity_id, year=year).first()
    rows = []
    for line in (p.lines.select_related("course") if p else []):
        sessions = line.sessions.exclude(status="cancelled")
        committed = sum((s.costs.aggregate(t=Sum("planned"))["t"] or ZERO for s in sessions), ZERO)
        done = sessions.filter(status="closed")
        actual = sum((s.costs.aggregate(t=Sum("actual"))["t"] or ZERO for s in done), ZERO)
        trained = Enrollment.objects.filter(session__in=done, status="passed").count()
        rows.append({"course": line.course.name, "seats": line.seats, "trained": trained, "budget": line.budget,
                     "committed": committed, "actual": actual})
    return _r(["course", "seats", "trained", "budget", "committed", "actual"], rows)


def hours(entity_id: int, start: dt.date, end: dt.date, **_kw) -> dict:
    """R02 — ISO 30414: hours, employees trained, % of the headcount, hours per employee."""
    qs = _closed(entity_id, start, end).exclude(status="no_show")
    total = qs.aggregate(t=Sum("hours"))["t"] or ZERO
    trained = qs.values("employee").distinct().count()
    headcount = hr.working_employees(entity_id, end).count()
    rows = [{"hours": total, "trained": trained, "headcount": headcount,
             "percent": round(Decimal(trained) * 100 / headcount, 1) if headcount else ZERO,
             "hours_per_employee": round(total / headcount, 1) if headcount else ZERO}]
    by_cat = defaultdict(lambda: [ZERO, set()])
    for en in qs.select_related("session__course__category"):
        cat = en.session.course.category.name if en.session.course.category_id else "—"
        by_cat[cat][0] += en.hours
        by_cat[cat][1].add(en.employee_id)
    for cat, (h, emps) in sorted(by_cat.items()):
        rows.append({"category": cat, "hours": h, "trained": len(emps)})
    return _r(["category", "hours", "trained", "headcount", "percent", "hours_per_employee"], rows)


def gaps(entity_id: int, **_kw) -> dict:
    """R03 — per job and skill: titulars, below the required level, coverage."""
    from ..models import EmployeeSkill
    rows = []
    working = hr.working_employees(entity_id)
    for r in JobSkillRequirement.objects.filter(entity_id=entity_id).select_related("job", "skill"):
        ids = list(working.filter(job_id=r.job_id).values_list("pk", flat=True))
        ok = EmployeeSkill.objects.filter(employee_id__in=ids, skill=r.skill, level__gte=r.level).count()
        rows.append({"job": r.job.name, "skill": r.skill.name, "required": r.level, "critical": r.critical,
                     "titulars": len(ids), "below": len(ids) - ok,
                     "coverage": round(Decimal(ok) * 100 / len(ids), 1) if ids else ZERO})
    return _r(["job", "skill", "required", "critical", "titulars", "below", "coverage"], rows)


def qualifications(entity_id: int, days: int = 90, **_kw) -> dict:
    """R05 — due within `days`, expired, missing against the jobs."""
    today = timezone.localdate()
    rows = []
    for q in Qualification.objects.filter(entity_id=entity_id, expires_on__isnull=False,
                                          expires_on__lte=today + dt.timedelta(days=days)).exclude(
            status="revoked").select_related("employee", "qtype").order_by("expires_on"):
        rows.append({"employee": q.employee.full_name, "number": q.employee.number, "qualification": q.qtype.name,
                     "expires_on": q.expires_on, "state": "expired" if q.expires_on < today else "due"})
    for m in qualifications_missing(entity_id, today):
        rows.append({**m, "expires_on": "", "state": "missing"})
    return _r(["employee", "number", "qualification", "expires_on", "state"], rows)


def costs(entity_id: int, start: dt.date, end: dt.date, **_kw) -> dict:
    """R06 — per course: sessions, participants, actual and funded costs, per participant and per hour."""
    rows = []
    sessions = Session.objects.filter(entity_id=entity_id, status="closed", ends_on__gte=start, ends_on__lte=end)
    for course_id in sessions.values_list("course", flat=True).distinct():
        ss = sessions.filter(course_id=course_id)
        c = SessionCost.objects.filter(session__in=ss).aggregate(a=Sum("actual"), f=Sum("funded"))
        actual, funded = c["a"] or ZERO, c["f"] or ZERO
        present = Enrollment.objects.filter(session__in=ss).exclude(status__in=("withdrawn", "no_show"))
        n, h = present.count(), present.aggregate(t=Sum("hours"))["t"] or ZERO
        rows.append({"course": ss.first().course.name, "sessions": ss.count(), "participants": n, "actual": actual,
                     "funded": funded, "per_participant": round((actual - funded) / n, 0) if n else ZERO,
                     "per_hour": round((actual - funded) / h, 0) if h else ZERO})
    return _r(["course", "sessions", "participants", "actual", "funded", "per_participant", "per_hour"], rows)


def satisfaction(entity_id: int, start: dt.date, end: dt.date, **_kw) -> dict:
    """R07 — average hot evaluation per course (anonymous when P08)."""
    anonymous = as_bool("evaluation.anonymous", entity_id)
    qs = Evaluation.objects.filter(entity_id=entity_id, kind="reaction", submitted_at__isnull=False,
                                   enrollment__session__ends_on__gte=start, enrollment__session__ends_on__lte=end)
    rows = []
    for row in qs.values("enrollment__session__course__name").annotate(n=Count("id")).order_by(
            "enrollment__session__course__name"):
        name = row["enrollment__session__course__name"]
        evs = qs.filter(enrollment__session__course__name=name)
        avg = sum((e.average or ZERO for e in evs), ZERO) / row["n"]
        item = {"course": name, "answers": row["n"], "average": round(avg, 2)}
        if not anonymous:
            item["respondents"] = ", ".join(e.enrollment.employee.full_name for e in evs)
        rows.append(item)
    return _r(["course", "answers", "average"] + ([] if anonymous else ["respondents"]), rows)


def history(entity_id: int, employee=None, **_kw) -> dict:
    """R08 — trainings of one employee."""
    rows = []
    if employee is not None:
        for en in Enrollment.objects.filter(employee=employee).exclude(status="withdrawn").select_related(
                "session__course").order_by("-session__starts_on"):
            rows.append({"course": en.session.course.name, "starts_on": en.session.starts_on,
                         "ends_on": en.session.ends_on, "hours": en.hours, "status": en.status,
                         "certificate": getattr(getattr(en, "certificate", None), "number", "")})
    return _r(["course", "starts_on", "ends_on", "hours", "status", "certificate"], rows)


REPORTS = {"plan": plan, "hours": hours, "gaps": gaps, "qualifications": qualifications, "costs": costs,
           "satisfaction": satisfaction}
