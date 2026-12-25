"""Portfolio health (  -style PMO): each open project gets green / amber / red from its schedule,
budget and risks, with the reasons in plain words."""

from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.db.models import Count, Q, Sum
from django.utils import timezone

from modules.projects.models import Milestone, Project
from omni.core.activation import is_enabled
from omni.core.settings import get_setting

NAME = "projects_portfolio"
RANK = {"green": 0, "amber": 1, "red": 2}


def _raid(project: Project) -> dict | None:
    if not is_enabled("projects_raid", project.entity_id):
        return None
    from addons.projects_raid.services import exposure

    return exposure(project)


def health(project: Project, today: dt.date | None = None) -> dict:
    today = today or timezone.localdate()
    reasons: list[tuple[str, str]] = []  # (level, reason)
    # Progress: tasks done / tasks linked (cancelled ones left out), milestones reached.
    tasks = project.task_links.exclude(task__status="cancelled").aggregate(
        n=Count("id"), done=Count("id", filter=Q(task__status="done"))
    )
    ms = list(project.milestones.all())
    reached = sum(1 for m in ms if m.status == Milestone.Status.REACHED)
    progress = round(100 * tasks["done"] / tasks["n"]) if tasks["n"] else (round(100 * reached / len(ms)) if ms else 0)
    span = max((project.end_date - project.start_date).days, 1)
    elapsed = min(max((today - project.start_date).days / span, 0), 1)
    # Schedule
    late = [
        m
        for m in ms
        if m.status == Milestone.Status.MISSED or (m.status == Milestone.Status.PENDING and m.due_date < today)
    ]
    if project.end_date < today and project.is_open:
        reasons.append(("red", f"Date de fin dépassée ({project.end_date:%d/%m/%Y})"))
    if late:
        reasons.append(("red" if len(late) > 1 else "amber", f"{len(late)} jalon(s) en retard"))
    if elapsed - progress / 100 > 0.25:
        reasons.append(("amber", f"Avancement {progress} % pour {round(elapsed * 100)} % du temps écoulé"))
    # Budget
    spent = project.budget_entries.aggregate(t=Sum("amount"))["t"] or Decimal("0")
    used = float(spent / project.budget_amount * 100) if project.budget_amount else 0.0
    tol = int(get_setting(NAME, "budget_tolerance", entity=project.entity_id) or 10)
    if project.budget_amount and used > 100:
        reasons.append(("red", f"Budget dépassé ({round(used)} %)"))
    elif project.budget_amount and used > elapsed * 100 + tol:
        reasons.append(("amber", f"Budget consommé {round(used)} % pour {round(elapsed * 100)} % du temps"))
    # Risks (add-on projects_raid)
    raid = _raid(project)
    if raid and raid["critical"]:
        reasons.append(("red", f"{raid['critical']} risque(s) ou problème(s) critique(s)"))
    elif raid and raid["issues"]:
        reasons.append(("amber", f"{raid['issues']} problème(s) ouvert(s)"))
    level = max((r[0] for r in reasons), key=RANK.get, default="green")
    nxt = min(
        (m for m in ms if m.status == Milestone.Status.PENDING and m.due_date >= today),
        key=lambda m: m.due_date,
        default=None,
    )
    return {
        "level": level,
        "reasons": [r[1] for r in reasons],
        "progress": progress,
        "elapsed": round(elapsed * 100),
        "spent": str(spent),
        "budget": str(project.budget_amount),
        "budget_used": round(used),
        "risks": raid,
        "next_milestone": {"name": nxt.name, "due_date": nxt.due_date.isoformat()} if nxt else None,
    }


def dashboard(projects, entity_id: int, today: dt.date | None = None) -> dict:
    today = today or timezone.localdate()
    rows, counts = [], {"green": 0, "amber": 0, "red": 0}
    budget = spent = Decimal("0")
    for p in projects:
        h = health(p, today)
        counts[h["level"]] += 1
        budget += p.budget_amount
        spent += Decimal(h["spent"])
        rows.append(
            {
                "id": str(p.pk),
                "code": p.code,
                "name": p.name,
                "status": p.status,
                "status_label": p.get_status_display(),
                "manager": p.manager.get_full_name() or p.manager.username,
                "start_date": p.start_date.isoformat(),
                "end_date": p.end_date.isoformat(),
                "currency": p.currency,
                "health": h,
            }
        )
    rows.sort(key=lambda r: (-RANK[r["health"]["level"]], r["end_date"]))
    # Upcoming milestones of the portfolio (next 30 days)
    ids = [r["id"] for r in rows]
    upcoming = [
        {"project": m.project.code, "project_id": str(m.project_id), "name": m.name, "due_date": m.due_date.isoformat()}
        for m in Milestone.objects.filter(
            project_id__in=ids,
            status=Milestone.Status.PENDING,
            due_date__gte=today,
            due_date__lte=today + dt.timedelta(days=30),
        )
        .select_related("project")
        .order_by("due_date")[:20]
    ]
    # Workload: active projects and open tasks per person (capacity view)
    limit = int(get_setting(NAME, "overload_projects", entity=entity_id) or 3)
    people: dict[int, dict] = {}
    for p in projects:
        if p.status != Project.Status.ACTIVE:
            continue
        for m in p.members.select_related("user"):
            row = people.setdefault(
                m.user_id,
                {"id": m.user_id, "name": m.user.get_full_name() or m.user.username, "projects": 0, "open_tasks": 0},
            )
            row["projects"] += 1
    from modules.tasks.models import Task

    for uid, row in people.items():
        row["open_tasks"] = Task.objects.filter(
            assignee_id=uid, entity_id=entity_id, status__in=["todo", "in_progress"]
        ).count()
        row["overloaded"] = row["projects"] > limit
    return {
        "counts": counts,
        "total": len(rows),
        "budget": str(budget),
        "spent": str(spent),
        "projects": rows,
        "upcoming": upcoming,
        "workload": sorted(people.values(), key=lambda r: (-r["projects"], r["name"])),
        "overload_limit": limit,
    }
