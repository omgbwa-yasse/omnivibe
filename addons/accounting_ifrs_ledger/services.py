"""IFRS restatement.

RG01 — each local account goes to the IFRS line of its longest mapped prefix (401 → "Trade payables").
RG02 — the accounts without a mapping are listed, with their balance: the report is still computed, but flagged.
RG03 — restatements of the year end are added (debit line +, credit line −); an adjustment uses two different lines
       and a positive amount.
RG04 — the IFRS balance keeps the total of the local balance (restatements are balanced by construction).
"""
from __future__ import annotations

from decimal import Decimal

from django.db.models.signals import pre_save
from django.dispatch import receiver

from omni.sector import RuleError, transition

from .models import Adjustment, Mapping, Report

ZERO = Decimal("0")


@receiver(pre_save, sender=Adjustment)
def _check(sender, instance: Adjustment, **_):
    if instance.debit_line_id == instance.credit_line_id or (instance.amount or 0) <= 0:
        raise RuleError("RG03", "A restatement uses two different lines and a positive amount.")


def line_for(code: str, maps: list[Mapping]):
    best = None
    for m in maps:
        if code.startswith(m.prefix) and (best is None or len(m.prefix) > len(best.prefix)):
            best = m
    return best.line if best else None


def compute(rep: Report, *, actor=None, **_):
    from modules.accounting.reports import trial_balance
    from modules.accounting.services import primary_ledger
    ledger = primary_ledger(rep.entity_id)
    tb = trial_balance(ledger, rep.start, rep.end)
    maps = list(Mapping.objects.filter(entity_id=rep.entity_id).select_related("line"))
    lines: dict[int, dict] = {}
    unmapped = []
    for r in tb["rows"]:
        bal = Decimal(str(r["closing"]))
        line = line_for(r["account"], maps)
        if line is None:
            unmapped.append({"account": r["account"], "name": r["name"], "balance": str(bal)})
            continue
        row = lines.setdefault(line.pk, {"code": line.code, "name": line.name, "statement": line.statement,
                                         "order": line.order, "local": ZERO, "restated": ZERO})
        row["local"] += bal
    for a in Adjustment.objects.filter(entity_id=rep.entity_id, year_end=rep.end).select_related(
            "debit_line", "credit_line"):
        for line, sign in ((a.debit_line, 1), (a.credit_line, -1)):
            row = lines.setdefault(line.pk, {"code": line.code, "name": line.name, "statement": line.statement,
                                             "order": line.order, "local": ZERO, "restated": ZERO})
            row["restated"] += sign * a.amount
    c = Decimal("0.01")
    rep.rows = [{**r, "local": str(r["local"].quantize(c)), "restated": str(r["restated"].quantize(c)),
                 "ifrs": str((r["local"] + r["restated"]).quantize(c))}
                for r in sorted(lines.values(), key=lambda x: (x["statement"], x["order"], x["code"]))]
    rep.unmapped = unmapped
    transition(rep, Report.State.DONE, allowed=(Report.State.DRAFT, Report.State.DONE), action="compute")
    rep.save()
    return rep
