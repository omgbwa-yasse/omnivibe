"""F10 / F11 — generic computation engine (no national rule here: everything comes from the dated references).

For one employee and one period: contract situation (module 31) → prorata (RG06) → items of the profile, fixed
and variable elements, in computation order → bases → amounts → rounding (RG09). Every line keeps its trace:
version used, constants and scales read, so the payslip is explainable and recomputable.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from decimal import Decimal

from django.db.models import Q, Sum

from modules.hr import interface as hr
from modules.hr.models import Employee

from .. import formula
from ..formula import D, round_to
from ..models import (
    Base,
    EmployerRegistration,
    FixedElement,
    PayItem,
    PayPeriod,
    PayProfile,
    PayrollFile,
    PayslipLine,
    VariableElement,
)
from ..settings import setting
from .references import apply_scale, constant_at, scale_at, version_at

ZERO = Decimal("0")
ROUNDING = {"unit": 0, "ten": -1, "hundred": -2}


@dataclass
class Line:
    item: PayItem
    label: str
    base: Decimal | None = None
    quantity: Decimal | None = None
    rate: Decimal | None = None
    employer_rate: Decimal | None = None
    amount: Decimal = ZERO
    employer_amount: Decimal = ZERO
    trace: dict = field(default_factory=dict)


@dataclass
class Result:
    employee: Employee
    situation: dict
    paid_days: Decimal = ZERO
    lines: list[Line] = field(default_factory=list)
    bases: dict[str, Decimal] = field(default_factory=dict)
    anomalies: list[tuple[str, bool, str]] = field(default_factory=list)
    unverified: set[str] = field(default_factory=set)

    @property
    def gross(self) -> Decimal:
        return sum((ln.amount for ln in self.lines if ln.item.kind == PayItem.Kind.EARNING), ZERO)

    @property
    def deductions(self) -> Decimal:
        return sum((ln.amount for ln in self.lines if ln.item.kind not in (PayItem.Kind.EARNING, PayItem.Kind.INFO)),
                   ZERO)

    @property
    def net(self) -> Decimal:
        return self.gross - self.deductions

    @property
    def employer_charges(self) -> Decimal:
        return sum((ln.employer_amount for ln in self.lines), ZERO)


# ── Contract situation and prorata (RG06) ───────────────────────────────────────────────────
def presence(employee: Employee, period: PayPeriod) -> tuple[dt.date, dt.date] | None:
    start = max(period.starts_on, employee.hired_on or period.starts_on)
    end = min(period.ends_on, employee.left_on or period.ends_on)
    return (start, end) if start <= end else None


def paid_days(entity_id: int, period: PayPeriod, start: dt.date, end: dt.date) -> tuple[Decimal, Decimal]:
    """(paid days, days of the period) according to P04: calendar days, or a 30-day month."""
    calendar_days = (period.ends_on - period.starts_on).days + 1
    present = (end - start).days + 1
    if str(setting("proration.method", entity_id)) == "thirty":
        if present == calendar_days:
            return Decimal(30), Decimal(30)
        return Decimal(min(30, present)), Decimal(30)
    return Decimal(present), Decimal(calendar_days)


def situation_for(employee: Employee, period: PayPeriod) -> dict | None:
    span = presence(employee, period)
    if span is None:
        return None
    for on in (span[1], span[0]):
        s = hr.situation(employee.pk, on)
        if s and s.get("in_force"):
            return {**s, "span": span}
    return None


# ── Inputs ──────────────────────────────────────────────────────────────────────────────────
def _inputs(employee: Employee, period: PayPeriod) -> tuple[dict[int, dict], list[VariableElement]]:
    """Fixed elements in force and variables of the period, summed per item; recalls kept apart."""
    per_item: dict[int, dict] = {}

    def add(item_id, q, r, a):
        row = per_item.setdefault(item_id, {"quantity": None, "rate": None, "amount": None})
        if q is not None:
            row["quantity"] = (row["quantity"] or ZERO) + q
        if r is not None:
            row["rate"] = r
        if a is not None:
            row["amount"] = (row["amount"] or ZERO) + a

    for f in FixedElement.objects.filter(employee=employee, valid_from__lte=period.ends_on).filter(
            Q(valid_to__isnull=True) | Q(valid_to__gte=period.starts_on)):
        add(f.item_id, f.quantity, f.rate, f.amount)
    recalls = []
    for v in VariableElement.objects.filter(period=period, employee=employee).select_related("item", "recall__origin"):
        if v.source == VariableElement.Source.RECALL:
            recalls.append(v)
        else:
            add(v.item_id, v.quantity, v.rate, v.amount)
    return per_item, recalls


def items_for(employee: Employee, file: PayrollFile | None, inputs: dict[int, dict]) -> list[PayItem]:
    profile = file.profile if file and file.profile_id else PayProfile.objects.filter(
        entity_id=employee.entity_id, code=str(setting("profile.default", employee.entity_id)), is_active=True).first()
    ids = set(profile.lines.values_list("item_id", flat=True)) if profile else set()
    ids |= set(inputs)
    if file:
        ids -= set(file.excluded_items.values_list("pk", flat=True))
    return list(PayItem.objects.filter(pk__in=ids, entity_id=employee.entity_id).order_by("order", "code"))


def cumul(employee: Employee, period: PayPeriod, code: str) -> Decimal:
    """Year to date (closed payslips of the same year, before the period) — RG10."""
    return PayslipLine.objects.filter(
        payslip__employee=employee, payslip__period__status=PayPeriod.Status.CLOSED, code=code,
        payslip__period__starts_on__year=period.starts_on.year,
        payslip__period__starts_on__lt=period.starts_on).aggregate(s=Sum("amount"))["s"] or ZERO


# ── Computation ─────────────────────────────────────────────────────────────────────────────
def compute(employee: Employee, period: PayPeriod, *, overrides: dict[int, dict] | None = None) -> Result | None:
    """Pure computation (nothing written). `overrides` replaces the inputs of some items (simulation, recall)."""
    entity_id = employee.entity_id
    on = period.ends_on
    sit = situation_for(employee, period)
    if sit is None:
        return None
    start, end = sit["span"]
    days, period_days = paid_days(entity_id, period, start, end)
    res = Result(employee=employee, situation={k: str(v) for k, v in sit.items() if k != "span"}, paid_days=days)
    file = PayrollFile.objects.filter(employee=employee).select_related("profile", "grid").first()
    inputs, recalls = _inputs(employee, period)
    if overrides:
        inputs.update(overrides)
    salary = D(sit.get("base_salary") or 0)
    if file and file.grid_id:
        from .references import _at
        cell = _at(file.grid.cells.filter(category=sit.get("category") or "", step=sit.get("step") or ""), on)
        if cell:
            salary = cell.amount
    weekly = D(sit.get("weekly_hours") or 40)
    reg = EmployerRegistration.objects.filter(entity_id=entity_id).first()
    seniority = hr.seniority_months(employee, on)
    variables: dict[str, object] = {
        "jours_payes": days, "jours_periode": period_days, "prorata": days / period_days if period_days else ZERO,
        "heures": (weekly * 52 / 12).quantize(Decimal("0.01")), "salaire_base": salary,
        "anciennete_mois": seniority, "anciennete_ans": seniority // 12, "enfants": sit.get("children_in_charge") or 0,
        "categorie": sit.get("category") or "", "echelon": sit.get("step") or "", "mois": period.starts_on.month,
        "regime_pf": reg.family_regime if reg else "", "classe_at": reg.risk_class if reg else ""}
    ceilings = dict(Base.objects.filter(entity_id=entity_id).values_list("code", "ceiling_constant"))
    sums: dict[str, Decimal] = {code: ZERO for code in ceilings}
    computed: dict[str, Line] = {}
    default_rounding = str(setting("rounding.default", entity_id) or "unit")

    def const(code: str) -> Decimal:
        v = constant_at(entity_id, code, on)
        if v is None:
            res.anomalies.append(("A07", True, f"No value of {code} on {on}."))
            return ZERO
        if v.verify:
            res.unverified.add(code)
        return v.value

    def base(code: str) -> Decimal:
        total = sums.get(code, ZERO)
        ceiling = ceilings.get(code)
        return min(total, const(ceiling)) if ceiling else total

    def bareme(code: str, x: Decimal) -> Decimal:
        v = scale_at(entity_id, code, on)
        if v is None:
            res.anomalies.append(("A07", True, f"No scale {code} on {on}."))
            return ZERO
        if v.verify:
            res.unverified.add(code)
        return apply_scale(v, x)

    ctx = formula.Context(variables=variables, base=base, rub=lambda c: computed[c].amount if c in computed else ZERO,
                          rubp=lambda c: computed[c].employer_amount if c in computed else ZERO, const=const,
                          bareme=bareme, cumul=lambda c: cumul(employee, period, c))

    def rounded(item: PayItem, value: Decimal) -> Decimal:
        mode = item.rounding or default_rounding
        return value.quantize(Decimal("0.01")) if mode == "none" else round_to(value, ROUNDING.get(mode, 0))

    def feed(version, amount: Decimal) -> None:
        for code in version.bases or []:
            sums[code] = sums.get(code, ZERO) + amount

    recalls_of: dict[int, list[VariableElement]] = {}
    for v in recalls:
        recalls_of.setdefault(v.item_id, []).append(v)
    for item in items_for(employee, file, {**inputs, **{k: {} for k in recalls_of}}):
        version = version_at(item, on)
        if version is None:
            res.anomalies.append(("A07", True, f"Item {item.code} has no version valid on {on}."))
            continue
        given = inputs.get(item.pk, {})
        variables.update({"quantite": D(given.get("quantity") or 0), "taux": D(given.get("rate") or 0),
                          "montant": D(given.get("amount") or 0)})
        ctx.used = {}
        b = formula.evaluate(version.base, ctx)
        r = formula.evaluate(version.rate, ctx)
        er = formula.evaluate(version.employer_rate, ctx)
        a = formula.evaluate(version.amount, ctx)
        ea = formula.evaluate(version.employer_amount, ctx)
        amount = D(a) if a is not None else (D(b) * D(r) / 100 if b is not None and r is not None else ZERO)
        employer = D(ea) if ea is not None else (D(b) * D(er) / 100 if b is not None and er is not None else ZERO)
        amount, employer = rounded(item, amount), rounded(item, employer)
        for v in recalls_of.get(item.pk, []):              # F14: difference of a closed period, at its place
            res.lines.append(Line(item=item, label=f"Rappel {v.recall.origin if v.recall else ''} : {item.name}",
                                  amount=D(v.amount or 0), employer_amount=D(v.employer_amount or 0),
                                  trace={"recall": str(v.recall_id)}))
            if item.kind == PayItem.Kind.EARNING:
                feed(version, D(v.amount or 0))
        if amount == 0 and employer == 0:
            continue
        line = Line(item=item, label=item.name, base=D(b) if b is not None else None,
                    quantity=D(given["quantity"]) if given.get("quantity") is not None else None,
                    rate=D(r) if r is not None else (D(given["rate"]) if given.get("rate") is not None else None),
                    employer_rate=D(er) if er is not None else None, amount=amount, employer_amount=employer,
                    trace={"version": str(version.valid_from), "used": {k: sorted(v) for k, v in ctx.used.items()}})
        computed[item.code] = line
        res.lines.append(line)
        if item.kind == PayItem.Kind.EARNING:
            feed(version, amount)
    res.lines.sort(key=lambda ln: (ln.item.order, ln.item.code, "recall" in ln.trace))
    res.bases = {code: base(code) for code in sums}
    res.situation["salary"] = str(salary)
    return res
