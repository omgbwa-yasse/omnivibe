"""Project budgets.

RG01 — the actual of an envelope is the sum of the analytic lines of its section on the accounts of its prefix
       (debit positive), from the start of the project (or all lines).
RG02 — at `alert_percent` % an event budgets_projects.alert is raised once per refresh crossing; above 100 % the
       event budgets_projects.overrun.
RG03 — the planned amount is positive; the section belongs to the entity of the project.
"""
from __future__ import annotations

from decimal import Decimal

from django.db.models import Sum
from django.db.models.signals import pre_save
from django.dispatch import receiver
from django.utils import timezone

from omni.sector import RuleError, emit

from .models import ProjectBudget


@receiver(pre_save, sender=ProjectBudget)
def _check(sender, instance: ProjectBudget, **_):
    if instance.planned <= 0:
        raise RuleError("RG03", "The planned amount is positive.", "planned")
    if instance.section.entity_id != instance.project.entity_id:
        raise RuleError("RG03", "Choose a section of the project's entity.", "section")


def refresh(b: ProjectBudget, *, actor=None, **_):
    from modules.analytic.models import AnalyticLine
    qs = AnalyticLine.objects.filter(section=b.section, account_code__startswith=b.account_prefix)
    start = getattr(b.project, "start_date", None) or getattr(b.project, "starts_on", None)
    if start:
        qs = qs.filter(date__gte=start)
    before = b.rate
    b.actual = qs.aggregate(s=Sum("amount"))["s"] or Decimal(0)
    b.refreshed_at = timezone.now()
    b.save()
    if b.rate > 100 >= before:
        emit("budgets_projects.overrun", b, rate=str(b.rate))
    elif b.rate >= b.alert_percent > before:
        emit("budgets_projects.alert", b, rate=str(b.rate))
    return b


def refresh_all() -> int:
    n = 0
    for b in ProjectBudget.objects.select_related("project", "section"):
        refresh(b)
        n += 1
    return n
