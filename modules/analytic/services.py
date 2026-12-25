"""Services of module 119 (docs/SPEC.md). Public interface: `distribute`, `section_totals`.

RG01 a section belongs to one axis; its parent is in the same axis; an archived section receives no new line;
RG02 the shares of a rule, or of a manual allocation, add up to exactly 100 % per axis;
RG03 a posted journal line is distributed once per axis: the active rule with the longest matching account prefix
     (then the lowest priority number) applies; P01 limits distribution to income and expense accounts; when no
     rule matches a mandatory axis, the line goes to the suspense section P02 (or stays « to allocate »);
RG04 analytic lines are never edited: a re-allocation replaces all the lines of a journal line on one axis;
RG05 the reversal of an entry creates opposite analytic lines with the same sections;
RG06 amounts are split by percentage, rounded to the currency, the rounding difference goes to the last share.
"""
from __future__ import annotations

import datetime as dt
from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q, Sum
from django.utils.translation import gettext as _

from omni.core import audit
from omni.core.permissions import ensure_perm, has_perm

from . import events, interop
from . import permissions as P
from . import settings as S
from .models import AnalyticLine, Axis, DistributionRule, RuleShare, Section

ZERO = Decimal(0)
HUNDRED = Decimal(100)
CENT = Decimal("0.01")
INCOME_EXPENSE = ("income", "expense")


def can(actor, entity_id: int) -> list[str]:
    return [p for p in P.ALL if has_perm(actor, p, entity_id=entity_id)]


def _invalid(field: str, message: str) -> ValidationError:
    return ValidationError({field: [message]})


def _pct(value, field: str = "percent") -> Decimal:
    try:
        p = Decimal(str(value).replace(",", ".").strip())
    except (InvalidOperation, AttributeError):
        raise _invalid(field, _("Enter a percentage.")) from None
    if p <= 0 or p > HUNDRED:
        raise _invalid(field, _("A share is between 0 and 100 %."))
    return p


# ---- F01 Axes ------------------------------------------------------------------------------------------------
@transaction.atomic
def save_axis(*, actor, entity_id: int, code: str, label: str, mandatory: bool = False,
              axis: Axis | None = None) -> Axis:
    ensure_perm(actor, P.ADMIN, entity_id=entity_id)
    code, label = code.strip().lower(), label.strip()
    if not label:
        raise _invalid("label", _("Give the axis a name."))
    if axis is None:
        if not code:
            raise _invalid("code", _("Give the axis a code."))
        if Axis.objects.filter(entity_id=entity_id, code=code).exists():
            raise _invalid("code", _("This code is already used."))
        axis = Axis(entity_id=entity_id, code=code, order=Axis.objects.filter(entity_id=entity_id).count())
    axis.labels = {**(axis.labels or {}), "fr": label, "en": axis.labels.get("en", label) if axis.labels else label}
    axis.mandatory = bool(mandatory)
    axis.save()
    audit.log(actor=actor, action="analytic.axis_saved", obj=axis, entity_id=entity_id)
    return axis


@transaction.atomic
def set_axis_active(*, actor, axis: Axis, active: bool) -> Axis:
    ensure_perm(actor, P.ADMIN, entity_id=axis.entity_id)
    axis.is_active = active
    axis.save(update_fields=["is_active"])
    return axis


# ---- F02 Sections --------------------------------------------------------------------------------------------
@transaction.atomic
def save_section(*, actor, axis: Axis, code: str, name: str, parent_id=None, unit_id=None,
                 section: Section | None = None) -> Section:
    """F02 — RG01."""
    ensure_perm(actor, P.ADMIN, entity_id=axis.entity_id)
    code, name = code.strip().lower(), name.strip()
    if not name:
        raise _invalid("name", _("Give the section a name."))
    if section is None:
        if not code:
            raise _invalid("code", _("Give the section a code."))
        if Section.objects.filter(axis=axis, code=code).exists():
            raise _invalid("code", _("This code is already used in this axis."))
        section = Section(entity_id=axis.entity_id, axis=axis, code=code, created_by=actor)
    parent = None
    if parent_id:
        parent = Section.objects.filter(pk=parent_id, axis=axis).first()
        if parent is None:
            raise _invalid("parent_id", _("The parent section must belong to the same axis."))
        node = parent
        while node is not None:                                   # no cycle
            if section.pk and node.pk == section.pk:
                raise _invalid("parent_id", _("A section cannot be placed under itself."))
            node = node.parent
    section.name, section.parent, section.unit_id = name, parent, unit_id or None
    section.updated_by = actor
    section.save()
    audit.log(actor=actor, action="analytic.section_saved", obj=section, entity_id=axis.entity_id)
    return section


@transaction.atomic
def set_section_active(*, actor, section: Section, active: bool) -> Section:
    ensure_perm(actor, P.ADMIN, entity_id=section.entity_id)
    if not active and section.children.filter(is_active=True).exists():
        raise _invalid("section", _("Archive the sub-sections first."))
    section.is_active = active
    section.save(update_fields=["is_active", "updated_at"])
    audit.log(actor=actor, action="analytic.section_" + ("restored" if active else "archived"), obj=section,
              entity_id=section.entity_id)
    return section


# ---- F03 Rules -----------------------------------------------------------------------------------------------
def _shares(axis: Axis, shares: list[dict]) -> list[tuple[Section, Decimal]]:
    """RG02 — sections of the axis, active, each once, total 100 %."""
    out: list[tuple[Section, Decimal]] = []
    seen = set()
    for s in shares or []:
        section = Section.objects.filter(pk=s.get("section_id"), axis=axis, is_active=True).first()
        if section is None:
            raise _invalid("shares", _("Choose active sections of the axis."))
        if section.pk in seen:
            raise _invalid("shares", _("A section appears twice."))
        seen.add(section.pk)
        out.append((section, _pct(s.get("percent"), "shares")))
    if not out:
        raise _invalid("shares", _("Give at least one section."))
    if sum((p for _s, p in out), ZERO) != HUNDRED:
        raise _invalid("shares", _("The shares must add up to 100 %."))
    return out


@transaction.atomic
def save_rule(*, actor, axis: Axis, name: str, account_prefix: str, shares: list[dict], journal_code: str = "",
              priority: int = 10, starts_on: dt.date | None = None, ends_on: dt.date | None = None,
              rule: DistributionRule | None = None) -> DistributionRule:
    """F03 — RG02, RG03."""
    ensure_perm(actor, P.ADMIN, entity_id=axis.entity_id)
    prefix = account_prefix.strip()
    if not prefix or not prefix.replace(".", "").isalnum():
        raise _invalid("account_prefix", _("Give the start of the account numbers (for example 62)."))
    if starts_on and ends_on and ends_on < starts_on:
        raise _invalid("ends_on", _("The end date is before the start date."))
    parts = _shares(axis, shares)
    rule = rule or DistributionRule(entity_id=axis.entity_id, axis=axis, created_by=actor)
    rule.name = name.strip() or prefix
    rule.account_prefix, rule.journal_code = prefix, journal_code.strip()
    rule.priority, rule.starts_on, rule.ends_on, rule.updated_by = int(priority or 10), starts_on, ends_on, actor
    rule.save()
    rule.shares.all().delete()
    RuleShare.objects.bulk_create([RuleShare(rule=rule, section=s, percent=p) for s, p in parts])
    audit.log(actor=actor, action="analytic.rule_saved", obj=rule, entity_id=axis.entity_id,
              data={"prefix": prefix, "shares": {s.code: str(p) for s, p in parts}})
    return rule


@transaction.atomic
def set_rule_active(*, actor, rule: DistributionRule, active: bool) -> DistributionRule:
    ensure_perm(actor, P.ADMIN, entity_id=rule.entity_id)
    rule.is_active = active
    rule.save(update_fields=["is_active", "updated_at"])
    return rule


# ---- F04 Distribution ----------------------------------------------------------------------------------------
def _rule_for(axis: Axis, account_code: str, journal_code: str, on: dt.date) -> DistributionRule | None:
    rules = [r for r in axis.rules.filter(is_active=True).filter(Q(starts_on__isnull=True) | Q(starts_on__lte=on))
             .filter(Q(ends_on__isnull=True) | Q(ends_on__gte=on))
             if account_code.startswith(r.account_prefix) and (not r.journal_code or r.journal_code == journal_code)]
    rules.sort(key=lambda r: (-len(r.account_prefix), r.priority))
    return rules[0] if rules else None


def _split(amount: Decimal, parts: list[tuple[Section, Decimal]]) -> list[tuple[Section, Decimal, Decimal]]:
    """RG06 — rounded shares, the difference on the last one."""
    out, given = [], ZERO
    for i, (section, pct) in enumerate(parts):
        value = (amount - given) if i == len(parts) - 1 else (amount * pct / HUNDRED).quantize(CENT, ROUND_HALF_UP)
        given += value
        out.append((section, pct, value))
    return out


def distribute(entity_id: int, account_code: str, amount, date: dt.date, journal_code: str = "") -> dict:
    """Public interface — proposed distribution of an amount on every active axis (nothing is saved)."""
    amount = Decimal(str(amount))
    out = {}
    for axis in Axis.objects.filter(entity_id=entity_id, is_active=True):
        rule = _rule_for(axis, account_code, journal_code, date)
        if rule:
            parts = [(s.section, s.percent) for s in rule.shares.select_related("section")]
            out[axis.code] = [{"section": s.code, "percent": str(p), "amount": str(v)}
                              for s, p, v in _split(amount, parts)]
    return out


def _write(entity_id: int, axis: Axis, ln: interop.PostedLine, parts, source: str, actor=None) -> int:
    rows = [AnalyticLine(entity_id=entity_id, axis=axis, section=s, date=ln.date, amount=v,
                         account_code=ln.account_code, account_kind=ln.account_kind, label=ln.label[:200],
                         entry_id=ln.entry_id,
                         entry_number=ln.entry_number, journal_line_id=ln.id, percent=p, source=source,
                         created_by=actor) for s, p, v in _split(ln.amount, parts)]
    AnalyticLine.objects.bulk_create(rows)
    return len(rows)


@transaction.atomic
def distribute_entry(*, entity_id: int, entry_id: str) -> int:
    """A01 — called when an entry is posted (RG03). Idempotent: lines already distributed are skipped."""
    lines = interop.entry_lines(entry_id)
    if not lines:
        return 0
    only = S.only_income_expense(entity_id)
    suspense_code = S.unmatched_section(entity_id)
    done = set(AnalyticLine.objects.filter(entry_id=entry_id).values_list("journal_line_id", "axis_id"))
    created = 0
    for axis in Axis.objects.filter(entity_id=entity_id, is_active=True):
        for ln in lines:
            if (ln.id, axis.pk) in done or ln.amount == 0 or (only and ln.account_kind not in INCOME_EXPENSE):
                continue
            rule = _rule_for(axis, ln.account_code, ln.journal_code, ln.date)
            if rule:
                parts = [(s.section, s.percent) for s in rule.shares.select_related("section")
                         if s.section.is_active]
                if parts and sum((p for _s, p in parts), ZERO) == HUNDRED:
                    created += _write(entity_id, axis, ln, parts, AnalyticLine.Source.RULE)
                    continue
            if axis.mandatory and suspense_code:
                suspense = Section.objects.filter(axis=axis, code=suspense_code, is_active=True).first()
                if suspense:
                    created += _write(entity_id, axis, ln, [(suspense, HUNDRED)], AnalyticLine.Source.SUSPENSE)
    if created:
        events.emit(events.DISTRIBUTED, entity_id=entity_id, entry_id=entry_id, lines=created)
    return created


@transaction.atomic
def mirror_reversal(*, entity_id: int, entry_id: str, reversal_id: str) -> int:
    """A02 — RG05: the reversal entry gets the opposite analytic lines."""
    if AnalyticLine.objects.filter(entry_id=reversal_id).exists():
        return 0
    original = sorted(interop.entry_lines(entry_id), key=lambda ln: ln.id)
    mirror = sorted(interop.entry_lines(reversal_id), key=lambda ln: ln.id)
    twin = {o.id: r for o, r in zip(original, mirror, strict=False)}       # same order: see reverse_entry
    rows = []
    for a in AnalyticLine.objects.filter(entry_id=entry_id):
        r = twin.get(a.journal_line_id)
        if r is None:
            continue
        rows.append(AnalyticLine(entity_id=entity_id, axis_id=a.axis_id, section_id=a.section_id, date=r.date,
                                 amount=-a.amount, account_code=a.account_code, account_kind=a.account_kind,
                                 label=a.label, entry_id=reversal_id, entry_number=r.entry_number,
                                 journal_line_id=r.id, percent=a.percent, source=AnalyticLine.Source.REVERSAL))
    AnalyticLine.objects.bulk_create(rows)
    return len(rows)


@transaction.atomic
def reallocate(*, actor, entity_id: int, journal_line_id: int, axis: Axis, shares: list[dict]) -> list[AnalyticLine]:
    """F05 — manual (re)allocation of one posted line on one axis (RG02, RG04)."""
    ensure_perm(actor, P.ALLOCATE, entity_id=entity_id)
    if axis.entity_id != entity_id:
        raise _invalid("axis_id", _("Unknown axis."))
    ln = interop.line(journal_line_id, entity_id)
    if ln is None:
        raise _invalid("journal_line_id", _("Choose a line of a posted entry."))
    parts = _shares(axis, shares)
    previous = AnalyticLine.objects.filter(journal_line_id=ln.id, axis=axis).exclude(
        source=AnalyticLine.Source.REVERSAL)
    before = {a.section.code: str(a.percent) for a in previous.select_related("section")}
    previous.delete()
    _write(entity_id, axis, ln, parts, AnalyticLine.Source.MANUAL, actor)
    audit.log(actor=actor, action="analytic.line_reallocated", obj=axis, entity_id=entity_id,
              data={"journal_line": ln.id, "axis": axis.code, "before": before,
                    "after": {s.code: str(p) for s, p in parts}})
    events.emit(events.REALLOCATED, entity_id=entity_id, journal_line_id=ln.id, axis=axis.code)
    return list(AnalyticLine.objects.filter(journal_line_id=ln.id, axis=axis))


@transaction.atomic
def rebuild(*, actor, entity_id: int, start: dt.date, end: dt.date) -> int:
    """F06 — distribute the posted entries of a period that have no analytic line yet (module installed late,
    rules added afterwards). Manual allocations are kept."""
    ensure_perm(actor, P.ADMIN, entity_id=entity_id)
    if end < start:
        raise _invalid("end", _("The end date is before the start date."))
    entries = {ln.entry_id for ln in interop.posted_lines(entity_id, start, end, None, limit=100000)}
    created, reversals = 0, []
    for e in sorted(entries):
        original = interop.reversed_from(e)
        if original:
            reversals.append((original, e))
        else:
            created += distribute_entry(entity_id=entity_id, entry_id=e)
    for original, e in reversals:                                       # after their originals (RG05)
        created += mirror_reversal(entity_id=entity_id, entry_id=original, reversal_id=e)
    return created


# ---- F07 Reports ---------------------------------------------------------------------------------------------
def section_totals(entity_id: int, axis: Axis, start: dt.date | None = None, end: dt.date | None = None) -> list[dict]:
    """Public interface — R01: expenses, income and result per section, rolled up to the parents."""
    qs = AnalyticLine.objects.filter(entity_id=entity_id, axis=axis)
    if start:
        qs = qs.filter(date__gte=start)
    if end:
        qs = qs.filter(date__lte=end)
    own: dict = defaultdict(lambda: {"expense": ZERO, "income": ZERO, "other": ZERO})
    for row in qs.values("section_id", "account_kind").annotate(total=Sum("amount")):
        kind = row["account_kind"] if row["account_kind"] in INCOME_EXPENSE else "other"
        own[row["section_id"]][kind] += row["total"] or ZERO
    sections = list(Section.objects.filter(axis=axis).order_by("code"))
    by_id = {s.pk: s for s in sections}
    total: dict = defaultdict(lambda: {"expense": ZERO, "income": ZERO, "other": ZERO})
    for sid, values in own.items():
        node = by_id.get(sid)
        while node is not None:
            for k, v in values.items():
                total[node.pk][k] += v
            node = by_id.get(node.parent_id) if node.parent_id else None

    def depth(s: Section) -> int:
        d, node = 0, s
        while node.parent_id and node.parent_id in by_id:
            d, node = d + 1, by_id[node.parent_id]
        return d

    out = []
    for s in sections:
        t = total[s.pk]
        if not s.is_active and not any(t.values()):
            continue
        expense, income = t["expense"], -t["income"]             # debit positive → expense; credit → income
        out.append({"id": str(s.pk), "code": s.code, "name": s.name, "parent_id": str(s.parent_id or ""),
                    "depth": depth(s), "is_active": s.is_active, "expense": str(expense), "income": str(income),
                    "result": str(income - expense), "other": str(t["other"])})
    return out


def unallocated(entity_id: int, axis: Axis, start: dt.date | None, end: dt.date | None) -> list[dict]:
    """R02 — posted income and expense lines without analytic line on the axis."""
    lines = interop.posted_lines(entity_id, start, end, INCOME_EXPENSE)
    done = set(AnalyticLine.objects.filter(entity_id=entity_id, axis=axis,
                                           journal_line_id__in=[ln.id for ln in lines])
               .values_list("journal_line_id", flat=True))
    return [{"id": ln.id, "date": ln.date.isoformat(), "entry_number": ln.entry_number, "account": ln.account_code,
             "kind": ln.account_kind, "label": ln.label, "amount": str(ln.amount)}
            for ln in lines if ln.id not in done]
