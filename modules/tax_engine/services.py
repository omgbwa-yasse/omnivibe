"""Services of module 26 (docs/SPEC.md). Public interface for other modules: `compute`, `rate_at`.

RG01 the rate applied is the one in force at the document date;
RG02 dated rates of one tax never overlap — adding a later rate closes the open one the day before;
RG03 a cascading tax enters the base of the following taxes; a "percent of tax" applies to the previous tax;
RG04 rounding per line or on the document total (P01), with the minor unit of the currency (ISO 4217);
RG05 prices including tax: the base is derived so that base + taxes = amount entered;
RG06 the partner regime substitutes or removes taxes (TaxMapping);
RG07 a used tax is archived, never deleted; an archived tax is refused in new computations;
RG08 a withheld tax is deducted from the total.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core import audit
from omni.core.currencies import parse_amount, round_money
from omni.core.models import Entity
from omni.core.packs import finance_data
from omni.core.permissions import ensure_perm

from . import events
from . import permissions as P
from .models import Tax, TaxGroup, TaxGroupItem, TaxMapping, TaxRate, TaxRegime
from .settings import prices_include_tax, rounding_method

FIELDS = ("name", "kind", "scope", "cascade", "withholding", "account_sale", "account_purchase", "report_tag")
HUNDRED = Decimal(100)
PRECISION = Decimal("0.000001")


def _invalid(field_name: str, message: str) -> ValidationError:
    return ValidationError({field_name: [message]})


def _validate(tax: Tax) -> None:
    if not tax.name.strip():
        raise _invalid("name", _("This field is required."))
    if tax.kind not in Tax.Kind.values:
        raise _invalid("kind", _("Unknown calculation."))
    if tax.scope not in Tax.Scope.values:
        raise _invalid("scope", _("Unknown scope."))


# ---- F01 Taxes and dated rates ------------------------------------------------------------------

@transaction.atomic
def create_tax(*, actor, entity_id: int, code: str, name: str, value=None, valid_from: dt.date | None = None,
               **fields) -> Tax:
    """F01.1 — create a tax and, optionally, its first rate."""
    ensure_perm(actor, P.MANAGE, entity_id=entity_id)
    code = code.strip().lower()
    if not code:
        raise _invalid("code", _("This field is required."))
    if Tax.objects.filter(entity_id=entity_id, code=code).exists():
        raise _invalid("code", _("This code is already used."))
    tax = Tax(entity_id=entity_id, code=code, name=name.strip(), created_by=actor, updated_by=actor,
              **{k: v for k, v in fields.items() if k in FIELDS})
    _validate(tax)
    tax.save()
    if value not in (None, ""):
        _add_rate(tax, parse_amount(value, "value"), valid_from or timezone.localdate(), None)
    audit.log(actor=actor, action="tax.created", obj=tax, entity_id=entity_id, data={"code": code})
    events.emit(events.TAX_CREATED, tax_id=str(tax.pk), entity_id=entity_id, code=code)
    return tax


@transaction.atomic
def update_tax(*, actor, tax: Tax, **fields) -> Tax:
    """F01.2 — name, accounts, declaration box. The calculation cannot change once a rate exists."""
    ensure_perm(actor, P.MANAGE, entity_id=tax.entity_id)
    if tax.rates.exists() and any(k in fields and fields[k] != getattr(tax, k) for k in ("kind",)):
        raise _invalid("kind", _("The calculation cannot change once a rate exists: create another tax."))
    before = {k: getattr(tax, k) for k in fields if k in FIELDS}
    for k in before:
        setattr(tax, k, fields[k].strip() if isinstance(fields[k], str) else fields[k])
    _validate(tax)
    tax.updated_by = actor
    tax.save()
    changes = {k: [before[k], getattr(tax, k)] for k in before if before[k] != getattr(tax, k)}
    if changes:
        audit.log(actor=actor, action="tax.updated", obj=tax, entity_id=tax.entity_id,
                  data={k: [str(a), str(b)] for k, (a, b) in changes.items()})
        events.emit(events.TAX_UPDATED, tax_id=str(tax.pk), entity_id=tax.entity_id, changes=list(changes))
    return tax


def _add_rate(tax: Tax, value: Decimal, valid_from: dt.date, valid_until: dt.date | None) -> TaxRate:
    if valid_until and valid_until < valid_from:
        raise _invalid("valid_until", _("The end date is before the start date."))
    if tax.kind != Tax.Kind.FIXED and not (Decimal(0) <= value <= Decimal(1000)):
        raise _invalid("value", _("A rate is between 0 and 1000 %."))
    rates = list(tax.rates.select_for_update().order_by("valid_from"))
    for r in rates:                                                                      # RG02
        if r.valid_from >= valid_from:
            raise _invalid("valid_from", _("A rate already starts on or after this date."))
        if r.valid_until is None or r.valid_until >= valid_from:
            r.valid_until = valid_from - dt.timedelta(days=1)
            r.save(update_fields=["valid_until"])
    return TaxRate.objects.create(tax=tax, value=value, valid_from=valid_from, valid_until=valid_until)


@transaction.atomic
def add_rate(*, actor, tax: Tax, value, valid_from: dt.date, valid_until: dt.date | None = None) -> TaxRate:
    """F01.3 — new rate from a date (finance law). The previous rate ends the day before (RG02)."""
    ensure_perm(actor, P.MANAGE, entity_id=tax.entity_id)
    rate = _add_rate(tax, parse_amount(value, "value", allow_negative=False), valid_from, valid_until)
    audit.log(actor=actor, action="tax.rate_added", obj=tax, entity_id=tax.entity_id,
              data={"value": str(rate.value), "valid_from": valid_from.isoformat()})
    events.emit(events.RATE_ADDED, tax_id=str(tax.pk), entity_id=tax.entity_id, value=str(rate.value),
                valid_from=valid_from.isoformat())
    return rate


@transaction.atomic
def archive_tax(*, actor, tax: Tax) -> Tax:
    """F01.4 — RG07: archived, never deleted (documents keep their history)."""
    ensure_perm(actor, P.MANAGE, entity_id=tax.entity_id)
    if tax.archived_at is None:
        tax.archived_at = timezone.now()
        tax.save(update_fields=["archived_at"])
        audit.log(actor=actor, action="tax.archived", obj=tax, entity_id=tax.entity_id)
        events.emit(events.TAX_ARCHIVED, tax_id=str(tax.pk), entity_id=tax.entity_id)
    return tax


@transaction.atomic
def restore_tax(*, actor, tax: Tax) -> Tax:
    ensure_perm(actor, P.MANAGE, entity_id=tax.entity_id)
    tax.archived_at = None
    tax.save(update_fields=["archived_at"])
    audit.log(actor=actor, action="tax.restored", obj=tax, entity_id=tax.entity_id)
    return tax


# ---- F02 Groups and regimes ---------------------------------------------------------------------

@transaction.atomic
def save_group(*, actor, entity_id: int, code: str, name: str, tax_codes: list[str],
               group: TaxGroup | None = None) -> TaxGroup:
    """F02.1 — create or redefine a group: ordered taxes of the same entity."""
    ensure_perm(actor, P.MANAGE, entity_id=entity_id)
    code = code.strip().lower()
    if not code or not name.strip():
        raise _invalid("code", _("This field is required."))
    if not tax_codes:
        raise _invalid("taxes", _("Choose at least one tax."))
    taxes = {t.code: t for t in Tax.objects.filter(entity_id=entity_id, code__in=tax_codes, archived_at__isnull=True)}
    if missing := [c for c in tax_codes if c not in taxes]:
        raise _invalid("taxes", _("Unknown or archived tax: %(codes)s.") % {"codes": ", ".join(missing)})
    if group is None:
        if TaxGroup.objects.filter(entity_id=entity_id, code=code).exists():
            raise _invalid("code", _("This code is already used."))
        group = TaxGroup.objects.create(entity_id=entity_id, code=code, name=name.strip(), created_by=actor)
    else:
        group.name, group.updated_by = name.strip(), actor
        group.save()
        group.items.all().delete()
    TaxGroupItem.objects.bulk_create(TaxGroupItem(group=group, tax=taxes[c], order=i) for i, c in enumerate(tax_codes))
    audit.log(actor=actor, action="tax.group_saved", obj=group, entity_id=entity_id, data={"taxes": tax_codes})
    return group


@transaction.atomic
def set_mapping(*, actor, entity_id: int, regime_code: str, source_code: str, target_code: str = "") -> TaxMapping:
    """F02.2 — for a regime, replace a tax by another one, or remove it (empty target)."""
    ensure_perm(actor, P.MANAGE, entity_id=entity_id)
    regime = TaxRegime.objects.filter(entity_id=entity_id, code=regime_code).first()
    source = Tax.objects.filter(entity_id=entity_id, code=source_code).first()
    target = Tax.objects.filter(entity_id=entity_id, code=target_code).first() if target_code else None
    if regime is None:
        raise _invalid("regime", _("Unknown regime."))
    if source is None or (target_code and target is None):
        raise _invalid("source", _("Unknown tax."))
    mapping, _created = TaxMapping.objects.update_or_create(entity_id=entity_id, regime=regime, source=source,
                                                            defaults={"target": target})
    audit.log(actor=actor, action="tax.mapping_set", obj=regime, entity_id=entity_id,
              data={"source": source_code, "target": target_code})
    return mapping


# ---- F03 Defaults from the country pack (T11) ---------------------------------------------------

@transaction.atomic
def install_defaults(*, entity_id: int, actor=None) -> dict[str, int]:
    """Idempotent: creates the pack's regimes, taxes, rates, groups and substitutions that are missing.
    Never overwrites what the entity changed."""
    if actor is not None:
        ensure_perm(actor, P.MANAGE, entity_id=entity_id)
    data = finance_data(entity_id)
    counts = {"regimes": 0, "taxes": 0, "rates": 0, "groups": 0, "mappings": 0}
    if data is None:
        return counts
    for order, (code, label) in enumerate(getattr(data, "TAX_REGIMES", [])):
        _r, created = TaxRegime.objects.get_or_create(entity_id=entity_id, code=code,
                                                      defaults={"labels": {"fr": label}, "order": order})
        counts["regimes"] += created
    for spec in getattr(data, "TAXES", []):
        kind = {"percent_of_tax": Tax.Kind.PERCENT_OF_TAX, "fixed": Tax.Kind.FIXED}.get(spec["kind"], Tax.Kind.PERCENT)
        tax, created = Tax.objects.get_or_create(entity_id=entity_id, code=spec["code"], defaults={
            "name": spec["name"], "kind": kind, "scope": spec.get("scope", "both"),
            "cascade": spec.get("cascade", False), "withholding": spec.get("withholding", False),
            "account_sale": spec.get("account_sale", ""), "account_purchase": spec.get("account_purchase", ""),
            "report_tag": spec.get("report_tag", "")})
        counts["taxes"] += created
        for value, start, end in spec.get("rates", []):
            start_d = dt.date.fromisoformat(start)
            if not tax.rates.filter(valid_from=start_d).exists():
                TaxRate.objects.create(tax=tax, value=Decimal(value), valid_from=start_d,
                                       valid_until=dt.date.fromisoformat(end) if end else None)
                counts["rates"] += 1
    for spec in getattr(data, "TAX_GROUPS", []):
        group, created = TaxGroup.objects.get_or_create(entity_id=entity_id, code=spec["code"],
                                                        defaults={"name": spec["name"]})
        if created:
            for i, c in enumerate(spec["taxes"]):
                TaxGroupItem.objects.create(group=group, tax=Tax.objects.get(entity_id=entity_id, code=c), order=i)
            counts["groups"] += 1
    for regime_code, source, target in getattr(data, "TAX_MAPPINGS", []):
        regime = TaxRegime.objects.get(entity_id=entity_id, code=regime_code)
        src = Tax.objects.get(entity_id=entity_id, code=source)
        _m, created = TaxMapping.objects.get_or_create(
            entity_id=entity_id, regime=regime, source=src,
            defaults={"target": Tax.objects.get(entity_id=entity_id, code=target) if target else None})
        counts["mappings"] += created
    if any(counts.values()):
        events.emit(events.DEFAULTS_INSTALLED, entity_id=entity_id, **counts)
    return counts


# ---- F04 Computation (public interface) ---------------------------------------------------------

def rate_at(tax: Tax, on: dt.date) -> Decimal | None:
    """RG01 — value in force on `on`, or None."""
    r = next((r for r in tax.rates.all() if r.valid_from <= on and (r.valid_until is None or r.valid_until >= on)),
             None)
    return r.value if r is not None else None


@dataclass
class Line:
    key: str
    amount: Decimal
    quantity: Decimal = Decimal(1)
    taxes: list[str] = field(default_factory=list)     # tax codes
    group: str = ""                                    # or a group code


def _resolve(entity_id: int, line: Line, regime: str, direction: str, cache: dict) -> list[Tax]:
    if "taxes" not in cache:
        cache["taxes"] = {t.code: t for t in Tax.objects.filter(entity_id=entity_id).prefetch_related("rates")}
        cache["groups"] = {g.code: [i.tax.code for i in g.items.select_related("tax")]
                           for g in TaxGroup.objects.filter(entity_id=entity_id, archived_at__isnull=True)}
        cache["maps"] = {(m.regime.code, m.source.code): (m.target.code if m.target else "")
                         for m in TaxMapping.objects.filter(entity_id=entity_id).select_related("regime", "source",
                                                                                                  "target")}
    codes = list(line.taxes)
    if line.group:
        if line.group not in cache["groups"]:
            raise _invalid("group", _("Unknown tax group: %(code)s.") % {"code": line.group})
        codes += cache["groups"][line.group]
    result: list[Tax] = []
    for code in codes:
        code = cache["maps"].get((regime, code), code) if regime else code                 # RG06
        if not code:
            continue
        tax = cache["taxes"].get(code)
        if tax is None or not tax.is_active:                                                 # RG07
            raise _invalid("taxes", _("Unknown or archived tax: %(codes)s.") % {"codes": code})
        if tax.scope not in (Tax.Scope.BOTH, direction):
            raise _invalid("taxes", _("The tax %(code)s does not apply to this operation.") % {"code": code})
        if tax not in result:
            result.append(tax)
    return result


def _apply(taxes: list[tuple[Tax, Decimal]], base: Decimal, quantity: Decimal) -> list[Decimal]:
    """RG03 — tax amounts (unrounded) for a base."""
    running, previous, out = base, Decimal(0), []
    for tax, value in taxes:
        if tax.kind == Tax.Kind.FIXED:
            amount = value * quantity
        elif tax.kind == Tax.Kind.PERCENT_OF_TAX:
            amount = previous * value / HUNDRED
        else:
            amount = running * value / HUNDRED
        if tax.cascade:
            running += amount
        previous = amount
        out.append(amount)
    return out


def compute(*, entity_id: int, on: dt.date, lines: list[Line], currency: str, direction: str = "sale",
            regime: str = "", prices_include: bool | None = None) -> dict:
    """F04 — taxes of a document. Pure read: nothing is stored. Used by sales, purchases, payroll, POS…"""
    if direction not in ("sale", "purchase"):
        raise _invalid("direction", _("Choose sale or purchase."))
    if prices_include is None:
        prices_include = prices_include_tax(entity_id)
    per_line = rounding_method(entity_id) == "line"
    cache: dict = {}
    out_lines: list[dict] = []
    by_tax: dict[str, dict] = {}
    for line in lines:
        taxes = _resolve(entity_id, line, regime, direction, cache)
        valued = []
        for tax in taxes:
            value = rate_at(tax, on)
            if value is None:
                raise _invalid("taxes", _("No rate in force on %(date)s for %(code)s.") %
                               {"date": on.isoformat(), "code": tax.code})
            valued.append((tax, value))
        amount = Decimal(line.amount)
        if prices_include:                                                                   # RG05
            slope = sum((a for (t, _v), a in zip(valued, _apply(valued, Decimal(1), Decimal(0)), strict=True)
                         if not t.withholding), Decimal(0))
            fixed = sum((a for (t, _v), a in zip(valued, _apply(valued, Decimal(0), line.quantity), strict=True)
                         if not t.withholding), Decimal(0))
            base = (amount - fixed) / (1 + slope)
        else:
            base = amount
        base = round_money(base, currency) if per_line else base.quantize(PRECISION)
        detail, total_tax = [], Decimal(0)
        for (tax, value), raw in zip(valued, _apply(valued, base, line.quantity), strict=True):
            amt = round_money(raw, currency) if per_line else raw.quantize(PRECISION)
            if tax.withholding:                                                              # RG08
                amt = -amt
            total_tax += amt
            account = tax.account_sale if direction == "sale" else tax.account_purchase
            detail.append({"code": tax.code, "name": tax.name, "rate": str(value), "kind": tax.kind,
                           "amount": str(amt), "account": account, "report_tag": tax.report_tag})
            agg = by_tax.setdefault(tax.code, {"code": tax.code, "name": tax.name, "rate": str(value),
                                               "base": Decimal(0),
                                               "amount": Decimal(0), "account": account,
                                               "report_tag": tax.report_tag})
            agg["base"] += base
            agg["amount"] += amt
        if prices_include and per_line:
            # keep base + taxes equal to the amount entered: the rounding difference goes to the base
            base = amount - sum((Decimal(d["amount"]) for d in detail if not d["amount"].startswith("-")), Decimal(0))
        out_lines.append({"key": line.key, "base": str(base), "taxes": detail, "tax": str(total_tax),
                          "total": str(base + total_tax)})
    totals_tax = Decimal(0)
    summary = []
    for agg in by_tax.values():                                                              # RG04
        agg["base"], agg["amount"] = round_money(agg["base"], currency), round_money(agg["amount"], currency)
        totals_tax += agg["amount"]
        summary.append({**agg, "base": str(agg["base"]), "amount": str(agg["amount"])})
    total_base = round_money(sum((Decimal(line["base"]) for line in out_lines), Decimal(0)), currency)
    return {"currency": currency, "date": on.isoformat(), "prices_include_tax": prices_include,
            "rounding": "line" if per_line else "document", "lines": out_lines, "by_tax": summary,
            "totals": {"base": str(total_base), "tax": str(totals_tax), "total": str(total_base + totals_tax)}}


def entity_currency(entity_id: int) -> str:
    return Entity.objects.values_list("currency", flat=True).get(pk=entity_id)


def taxes_in_force(entity_id: int, on: dt.date):
    return Tax.objects.filter(entity_id=entity_id, archived_at__isnull=True, rates__valid_from__lte=on).filter(
        Q(rates__valid_until__isnull=True) | Q(rates__valid_until__gte=on)).distinct()
