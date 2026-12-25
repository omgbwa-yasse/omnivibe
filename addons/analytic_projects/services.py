"""Add-on analytic_projects: RG01 one section per project on the P01 axis (created if missing); RG02 closed or
cancelled project → section inactive; RG03 income and expense lines of documents born from a project go 100 % to
its section, once; RG04 board: income, charges, margin and budget per project."""

from __future__ import annotations

from decimal import Decimal

from django.db.models import Sum
from django.utils.text import slugify

from modules.analytic import interop
from modules.analytic import services as an
from modules.analytic.models import AnalyticLine, Axis, Section
from modules.projects.models import BudgetEntry, Project
from omni.core.activation import is_enabled
from omni.core.settings import get_setting

NAME = "analytic_projects"
Z = Decimal("0")


def axis(entity_id: int) -> Axis:
    code = str(get_setting(NAME, "axis_code", entity=entity_id) or "projects").lower()
    ax = Axis.objects.filter(entity_id=entity_id, code=code).first()
    if ax is None:
        ax = Axis.objects.create(
            entity_id=entity_id,
            code=code,
            labels={"fr": "Projets", "en": "Projects"},
            order=Axis.objects.filter(entity_id=entity_id).count(),
        )
    return ax


def section(project: Project) -> Section:
    ax = axis(project.entity_id)
    code = slugify(project.code)[:30] or str(project.pk)[:30]
    sec, _ = Section.objects.get_or_create(
        axis=ax,
        code=code,
        defaults={
            "entity_id": project.entity_id,
            "name": project.name[:150],
            "unit_id": getattr(project, "unit_id", None),
        },
    )
    active = project.status not in ("closed", "cancelled")
    if sec.is_active != active or sec.name != project.name[:150]:
        sec.is_active, sec.name = active, project.name[:150]
        sec.save(update_fields=["is_active", "name"])
    return sec


def on_project(event: str, payload: dict) -> None:
    eid = payload.get("entity_id")
    if not eid or not is_enabled(NAME, eid):
        return
    p = Project.objects.filter(pk=payload.get("project_id")).first()
    if p is not None:
        section(p)


def _project_of(entry_id: str, entity_id: int) -> Project | None:
    from modules.accounting.models import JournalEntry

    e = JournalEntry.objects.filter(pk=entry_id).only("source", "source_ref").first()
    if e is None or e.source not in ("sales", "purchases") or not e.source_ref:
        return None
    if e.source == "sales":
        from modules.sales.models import SalesDocument as Doc
    else:
        from modules.purchases.models import PurchaseOrder as Doc
    origin = Doc.objects.filter(pk=e.source_ref, entity_id=entity_id).values_list("origin", flat=True).first() or ""
    if not origin.startswith("projects:"):
        return None
    return Project.objects.filter(pk=origin.split(":")[1], entity_id=entity_id).first()


def allocate(entity_id: int, entry_id: str) -> int:
    project = _project_of(entry_id, entity_id)
    if project is None:
        return 0
    sec = section(project)
    done = set(AnalyticLine.objects.filter(entry_id=entry_id, axis=sec.axis).values_list("journal_line_id", flat=True))
    n = 0
    for ln in interop.entry_lines(entry_id):
        if ln.id in done or not ln.amount or ln.account_kind not in an.INCOME_EXPENSE:
            continue
        n += an._write(entity_id, sec.axis, ln, [(sec, Decimal(100))], AnalyticLine.Source.RULE)
    return n


def on_entry_posted(event: str, payload: dict) -> None:
    eid, entry_id = payload.get("entity_id"), payload.get("entry_id")
    if eid and entry_id and is_enabled(NAME, eid) and not interop.reversed_from(entry_id):
        allocate(eid, entry_id)


def sync(entity_id: int) -> int:
    return sum(1 for p in Project.objects.filter(entity_id=entity_id) if section(p))


def board(entity_id: int) -> list[dict]:
    ax = axis(entity_id)
    rows = []
    for p in Project.objects.filter(entity_id=entity_id).order_by("code"):
        code = slugify(p.code)[:30] or str(p.pk)[:30]
        lines = AnalyticLine.objects.filter(axis=ax, section__code=code)
        income = -(lines.filter(account_kind="income").aggregate(t=Sum("amount"))["t"] or Z)
        charges = lines.filter(account_kind="expense").aggregate(t=Sum("amount"))["t"] or Z
        direct = BudgetEntry.objects.filter(project=p).aggregate(t=Sum("amount"))["t"] or Z
        spent = charges + direct
        rows.append(
            {
                "id": str(p.pk),
                "code": p.code,
                "name": p.name,
                "status": p.status,
                "budget": str(p.budget_amount),
                "income": str(income.quantize(Z)),
                "charges": str(charges.quantize(Z)),
                "direct": str(direct.quantize(Z)),
                "margin": str((income - spent).quantize(Z)),
                "consumed": round(float(spent / p.budget_amount * 100)) if p.budget_amount else None,
            }
        )
    return rows
