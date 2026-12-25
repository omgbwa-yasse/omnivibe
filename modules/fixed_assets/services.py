"""Module 30 — services. Rules:
RG01 a draft is freely editable; in service, only the descriptive fields change (cost, dates, method are frozen).
RG02 the plan starts at the in-service date: straight-line pro rata temporis (P01 day basis) or declining balance
     (P02 coefficients, switch to straight-line when it gives more); the last year takes the remainder.
RG03 posted lines are frozen; planned lines are recomputed after any revaluation, from the posted accumulation.
RG04 depreciation is posted through `accounting.post_entry` (expense account / accumulated depreciation account),
     idempotent on the plan line.
RG05 disposal: past years posted, depreciation of the current year up to the disposal date, then one entry that
     removes gross value and depreciation and records the proceeds; gain or loss = price − net book value.
RG06 a main asset cannot be disposed while one of its components is still in service.
RG07 revaluation: difference between the new value and the net book value to the revaluation account (P04).
RG08 closing an inventory marks the assets not counted as missing and updates the locations seen.
"""
from __future__ import annotations

import datetime as dt
from decimal import ROUND_HALF_UP, Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from modules.accounting import services as acc
from omni.core import audit
from omni.core.errors import InvalidTransition
from omni.core.permissions import ensure_perm, has_perm

from . import events
from . import permissions as P
from . import settings as S
from .models import ZERO, Asset, Category, Count, DepreciationLine, Inventory, Method, Revaluation

CENT = Decimal("0.01")
DESCRIPTIVE = ("name", "location", "holder", "unit_id", "section_code", "serial_number", "note", "supplier",
               "invoice_reference")
FROZEN = ("category", "acquisition_date", "cost", "salvage_value", "method", "years", "parent")


def can(actor, entity_id: int) -> list[str]:
    return [p for p in P.ALL if has_perm(actor, p, entity_id=entity_id)]


def _invalid(field: str, message: str) -> ValidationError:
    return ValidationError({field: [message]})


def _money(value, field: str = "amount", allow_zero: bool = False) -> Decimal:
    try:
        v = Decimal(str(value).replace(" ", "").replace(",", ".").strip())
    except (ArithmeticError, ValueError):
        raise _invalid(field, _("Enter an amount.")) from None
    if v < 0 or (v == 0 and not allow_zero):
        raise _invalid(field, _("Enter a positive amount."))
    return v.quantize(CENT)


def _q(v: Decimal) -> Decimal:
    return v.quantize(CENT, rounding=ROUND_HALF_UP)


# ---------- categories ----------

def _check_accounts(entity_id: int, **accounts: str) -> None:
    codes = S._ledger_codes(entity_id)
    for field, code in accounts.items():
        if code not in codes:
            raise _invalid(field, _("Unknown account: %(code)s.") % {"code": code or "—"})


@transaction.atomic
def save_category(*, actor, entity_id: int, code: str, label: str, asset_account: str, depreciation_account: str,
                  expense_account: str, method: str = Method.LINEAR, years: int = 5,
                  disposal_expense_account: str = "81", disposal_income_account: str = "82",
                  category: Category | None = None) -> Category:
    ensure_perm(actor, P.ADMIN, entity_id=entity_id)
    code, label = code.strip().lower(), label.strip()
    if not code or not label:
        raise _invalid("code", _("Give the category a code and a label."))
    if method not in Method.values:
        raise _invalid("method", _("Choose a depreciation method."))
    if not 1 <= int(years) <= 100:
        raise _invalid("years", _("The useful life is between 1 and 100 years."))
    _check_accounts(entity_id, asset_account=asset_account, depreciation_account=depreciation_account,
                    expense_account=expense_account, disposal_expense_account=disposal_expense_account,
                    disposal_income_account=disposal_income_account)
    if Category.objects.filter(entity_id=entity_id, code=code).exclude(pk=getattr(category, "pk", None)).exists():
        raise _invalid("code", _("This code is already used."))
    c = category or Category(entity_id=entity_id)
    c.code, c.labels = code, {**(c.labels or {}), "fr": label, "en": (c.labels or {}).get("en") or label}
    c.asset_account, c.depreciation_account, c.expense_account = asset_account, depreciation_account, expense_account
    c.disposal_expense_account, c.disposal_income_account = disposal_expense_account, disposal_income_account
    c.method, c.years = method, int(years)
    c.save()
    audit.log(actor=actor, action="fixed_assets.category_saved", obj=c, entity_id=entity_id)
    return c


def set_category_active(*, actor, category: Category, active: bool) -> Category:
    ensure_perm(actor, P.ADMIN, entity_id=category.entity_id)
    category.is_active = active
    category.save(update_fields=["is_active"])
    return category


# ---------- assets ----------

@transaction.atomic
def save_asset(*, actor, entity_id: int, asset: Asset | None = None, **data) -> Asset:
    """F02 — create or edit an asset (RG01)."""
    ensure_perm(actor, P.MANAGE, entity_id=entity_id)
    a = asset or Asset(entity_id=entity_id, created_by=actor)
    if asset is not None and asset.state != Asset.State.DRAFT:
        if any(k in data and data[k] is not None for k in FROZEN):
            changed = [k for k in FROZEN if k in data and data[k] is not None
                       and str(data[k]) != str(getattr(a, k + "_id" if k in ("category", "parent") else k))]
            if changed:
                raise InvalidTransition(a.state, "edit")
        if asset.state != Asset.State.IN_SERVICE:
            raise InvalidTransition(a.state, "edit")
        for k in DESCRIPTIVE:
            if k in data and data[k] is not None:
                setattr(a, k, data[k])
    else:
        cat = data.get("category")
        if cat is not None and not isinstance(cat, Category):
            cat = Category.objects.filter(pk=cat, entity_id=entity_id, is_active=True).first()
            if cat is None:
                raise _invalid("category", _("Choose a category."))
        a.category = cat or getattr(a, "category", None)
        if a.category_id is None:
            raise _invalid("category", _("Choose a category."))
        for k in DESCRIPTIVE:
            if k in data and data[k] is not None:
                setattr(a, k, data[k])
        if "acquisition_date" in data and data["acquisition_date"]:
            a.acquisition_date = data["acquisition_date"]
        if not a.acquisition_date:
            raise _invalid("acquisition_date", _("Enter the acquisition date."))
        if data.get("cost") is not None:
            a.cost = _money(data["cost"], "cost")
        if not a.cost:
            raise _invalid("cost", _("Enter the acquisition cost."))
        if data.get("salvage_value") not in (None, ""):
            a.salvage_value = _money(data["salvage_value"], "salvage_value", allow_zero=True)
        if a.salvage_value >= a.cost:
            raise _invalid("salvage_value", _("The residual value must be lower than the cost."))
        a.method = data.get("method") or (a.method if asset else a.category.method)
        if a.method not in Method.values:
            raise _invalid("method", _("Choose a depreciation method."))
        a.years = int(data.get("years") or (a.years if asset else a.category.years))
        if not 1 <= a.years <= 100:
            raise _invalid("years", _("The useful life is between 1 and 100 years."))
        parent = data.get("parent")
        if parent:
            p = Asset.objects.filter(pk=parent, entity_id=entity_id).first()
            if p is None or p.pk == a.pk or p.parent_id:
                raise _invalid("parent", _("Choose a main asset (not a component)."))
            a.parent = p
        elif "parent" in data:
            a.parent = None
    if not (a.name or "").strip():
        raise _invalid("name", _("Give the asset a name."))
    a.updated_by = actor
    a.save()
    audit.log(actor=actor, action="fixed_assets.asset_saved", obj=a, entity_id=entity_id)
    return a


def delete_asset(*, actor, asset: Asset) -> None:
    ensure_perm(actor, P.MANAGE, entity_id=asset.entity_id)
    if asset.state != Asset.State.DRAFT or asset.components.exists():
        raise InvalidTransition(asset.state, "delete")
    audit.log(actor=actor, action="fixed_assets.asset_deleted", obj=asset, entity_id=asset.entity_id)
    asset.delete()


def _number(asset: Asset) -> str:
    prefix = S.number_prefix(asset.entity_id)
    head = f"{prefix}-{asset.acquisition_date.year}-"
    used = Asset.objects.select_for_update().filter(entity_id=asset.entity_id, number__startswith=head)
    last = max((int(n[len(head):]) for n in used.values_list("number", flat=True) if n[len(head):].isdigit()),
               default=0)
    return f"{head}{last + 1:04d}"


@transaction.atomic
def put_in_service(*, actor, asset: Asset, date: dt.date | None = None) -> Asset:
    """F03 — draft → in service; number and plan (RG02)."""
    ensure_perm(actor, P.MANAGE, entity_id=asset.entity_id)
    asset = Asset.objects.select_for_update().get(pk=asset.pk)
    if asset.state != Asset.State.DRAFT:
        raise InvalidTransition(asset.state, "in_service")
    day = date or asset.acquisition_date
    if day < asset.acquisition_date:
        raise _invalid("date", _("An asset is put in service on or after its acquisition."))
    asset.in_service_date, asset.state = day, Asset.State.IN_SERVICE
    asset.number = asset.number or _number(asset)
    asset.updated_by = actor
    asset.save()
    replan(asset)
    audit.log(actor=actor, action="fixed_assets.in_service", obj=asset, entity_id=asset.entity_id)
    events.emit(events.IN_SERVICE, entity_id=asset.entity_id, asset_id=str(asset.pk), number=asset.number,
                cost=str(asset.cost))
    return asset


# ---------- depreciation plan (RG02, RG03) ----------

def _units(entity_id: int, start: dt.date, end: dt.date) -> int:
    """Days from start to end inclusive, on the P01 basis (360: 30 days a month)."""
    if end < start:
        return 0
    if S.day_basis(entity_id) == 365:
        return (end - start).days + 1
    d1, d2 = min(start.day, 30), min(end.day, 30)
    return (end.year - start.year) * 360 + (end.month - start.month) * 30 + d2 - d1 + 1


def _end_of_life(asset: Asset) -> dt.date:
    s = asset.in_service_date
    try:
        same = s.replace(year=s.year + asset.years)
    except ValueError:                                  # 29 February
        same = s.replace(year=s.year + asset.years, day=28)
    return same - dt.timedelta(days=1)


def _coefficient(asset: Asset) -> Decimal:
    a, b, c = S.declining_coefficients(asset.entity_id)
    if asset.years < 3:
        return ZERO
    return a if asset.years <= 4 else b if asset.years <= 6 else c


def _months(start: dt.date, end: dt.date) -> int:
    return (end.year - start.year) * 12 + end.month - start.month + 1 if end >= start else 0


def plan_amounts(asset: Asset, cumulative: Decimal, from_year: int) -> list[tuple[int, dt.date, Decimal]]:
    """Planned amounts per year from `from_year`, for what remains to depreciate."""
    remaining = asset.gross - asset.salvage_value - cumulative
    if asset.method == Method.NONE or remaining <= 0:
        return []
    end = _end_of_life(asset)
    out: list[tuple[int, dt.date, Decimal]] = []
    year = from_year
    coef = _coefficient(asset)
    while remaining > 0 and year <= end.year:
        start = max(dt.date(year, 1, 1), asset.in_service_date)
        stop = min(dt.date(year, 12, 31), end)
        if year == end.year:
            amount = remaining
        elif asset.method == Method.DECLINING and coef:
            months_left = _months(dt.date(start.year, start.month, 1), end)
            months = _months(dt.date(start.year, start.month, 1), stop)
            book = asset.salvage_value + remaining                    # net book value at the start of the year
            declining = book * coef / asset.years * months / 12
            linear = remaining * months / months_left
            amount = _q(max(declining, linear))
        else:
            amount = _q(remaining * _units(asset.entity_id, start, stop) / _units(asset.entity_id, start, end))
        amount = min(amount, remaining)
        remaining -= amount
        out.append((year, stop, amount))
        year += 1
    return out


def replan(asset: Asset) -> None:
    """RG03 — keep the posted lines, recompute the planned ones."""
    asset.plan.filter(state=DepreciationLine.State.PLANNED).delete()
    if asset.state != Asset.State.IN_SERVICE:
        return
    posted = asset.plan.filter(state=DepreciationLine.State.POSTED).order_by("date")
    cumulative = posted.aggregate(s=Sum("amount"))["s"] or ZERO
    last = posted.last()
    from_year = last.year + 1 if last else asset.in_service_date.year
    rows = []
    for year, day, amount in plan_amounts(asset, cumulative, from_year):
        cumulative += amount
        rows.append(DepreciationLine(entity_id=asset.entity_id, asset=asset, year=year, date=day, amount=amount,
                                     cumulative=cumulative, book_value=asset.gross - cumulative))
    DepreciationLine.objects.bulk_create(rows)


def accumulated(asset: Asset) -> Decimal:
    return asset.plan.filter(state=DepreciationLine.State.POSTED).aggregate(s=Sum("amount"))["s"] or ZERO


def book_value(asset: Asset) -> Decimal:
    """Public interface — net book value from the posted depreciation."""
    return asset.gross - accumulated(asset)


# ---------- postings (RG04) ----------

def _post_line(line: DepreciationLine) -> DepreciationLine:
    a = line.asset
    cat = a.category
    entry = acc.post_entry(
        actor=None, entity_id=a.entity_id, journal_code=S.journal_code(a.entity_id), date=line.date,
        label=_("Depreciation %(year)s — %(asset)s") % {"year": line.year, "asset": str(a)},
        lines=[acc.LineIn(account=cat.expense_account, debit=line.amount, label=str(a)),
               acc.LineIn(account=cat.depreciation_account, credit=line.amount, label=str(a))],
        reference=a.number, source="fixed_assets", source_ref=f"dep:{line.pk}")
    line.state, line.entry_id, line.entry_number = DepreciationLine.State.POSTED, entry.pk, entry.number or ""
    line.save(update_fields=["state", "entry_id", "entry_number"])
    return line


@transaction.atomic
def post_depreciation(*, actor, entity_id: int, until: dt.date) -> dict:
    """F05 — post every planned line dated on or before `until`."""
    ensure_perm(actor, P.POST, entity_id=entity_id)
    lines = (DepreciationLine.objects.select_for_update()
             .filter(entity_id=entity_id, state=DepreciationLine.State.PLANNED, date__lte=until,
                     asset__state=Asset.State.IN_SERVICE)
             .select_related("asset__category").order_by("date", "asset__number"))
    count, total, last = 0, ZERO, None
    for line in lines:
        last = _post_line(line)
        count, total = count + 1, total + line.amount
    if last is not None:
        audit.log(actor=actor, action="fixed_assets.depreciation_posted", obj=last, entity_id=entity_id,
                  data={"until": until.isoformat(), "lines": count, "total": str(total)})
        events.emit(events.DEPRECIATION_POSTED, entity_id=entity_id, until=until.isoformat(), lines=count,
                    total=str(total))
    return {"lines": count, "total": total}


def _catch_up(asset: Asset, day: dt.date) -> None:
    """Post the planned years ended before `day`, and the current year pro rata up to `day`."""
    for line in asset.plan.filter(state=DepreciationLine.State.PLANNED, date__lt=day).order_by("date"):
        if line.year < day.year:
            _post_line(line)
    current = asset.plan.filter(state=DepreciationLine.State.PLANNED, year=day.year).first()
    if current is not None:
        start = max(dt.date(day.year, 1, 1), asset.in_service_date)
        part = _q(current.amount * _units(asset.entity_id, start, day)
                  / max(_units(asset.entity_id, start, current.date), 1))
        if part > 0:
            current.amount, current.date = part, day
            current.cumulative = accumulated(asset) + part
            current.book_value = asset.gross - current.cumulative
            current.save(update_fields=["amount", "date", "cumulative", "book_value"])
            _post_line(current)
    asset.plan.filter(state=DepreciationLine.State.PLANNED).delete()


# ---------- revaluation (RG07) ----------

@transaction.atomic
def revalue(*, actor, asset: Asset, date: dt.date, new_value, reason: str) -> Revaluation:
    ensure_perm(actor, P.DISPOSE, entity_id=asset.entity_id)
    asset = Asset.objects.select_for_update().select_related("category").get(pk=asset.pk)
    if asset.state != Asset.State.IN_SERVICE:
        raise InvalidTransition(asset.state, "revalue")
    if not reason.strip():
        raise _invalid("reason", _("Give the reason (expert report, decision)."))
    new_value = _money(new_value, "new_value")
    account = S.revaluation_account(asset.entity_id)
    _check_accounts(asset.entity_id, revaluation_account=account)
    _catch_up(asset, date - dt.timedelta(days=1))              # the value is assessed at the start of `date`
    before = book_value(asset)
    diff = new_value - before
    if diff == 0:
        raise _invalid("new_value", _("The new value equals the net book value."))
    cat = asset.category
    lines = ([acc.LineIn(account=cat.asset_account, debit=diff), acc.LineIn(account=account, credit=diff)] if diff > 0
             else [acc.LineIn(account=account, debit=-diff), acc.LineIn(account=cat.asset_account, credit=-diff)])
    r = Revaluation.objects.create(entity_id=asset.entity_id, asset=asset, date=date, previous_value=before,
                                   new_value=new_value, reason=reason.strip(), created_by=actor, updated_by=actor)
    entry = acc.post_entry(actor=None, entity_id=asset.entity_id, journal_code=S.journal_code(asset.entity_id),
                           date=date, label=_("Revaluation — %(asset)s") % {"asset": str(asset)}, lines=lines,
                           reference=asset.number, source="fixed_assets", source_ref=f"reval:{r.pk}")
    r.entry_number = entry.number or ""
    r.save(update_fields=["entry_number"])
    asset.revaluation += diff
    asset.save(update_fields=["revaluation", "updated_at"])
    replan(asset)
    audit.log(actor=actor, action="fixed_assets.revalued", obj=asset, entity_id=asset.entity_id,
              data={"before": str(before), "after": str(new_value)})
    events.emit(events.REVALUED, entity_id=asset.entity_id, asset_id=str(asset.pk), difference=str(diff))
    return r


# ---------- disposal (RG05, RG06) ----------

@transaction.atomic
def dispose(*, actor, asset: Asset, date: dt.date, price=0, counterpart_account: str = "", reason: str = "",
            scrap: bool = False) -> Asset:
    """F06 — sale (price > 0) or scrapping."""
    ensure_perm(actor, P.DISPOSE, entity_id=asset.entity_id)
    asset = Asset.objects.select_for_update().select_related("category").get(pk=asset.pk)
    if asset.state != Asset.State.IN_SERVICE:
        raise InvalidTransition(asset.state, "dispose")
    if asset.components.filter(state=Asset.State.IN_SERVICE).exists():
        raise _invalid("asset", _("Dispose of the components of this asset first."))
    if date < asset.in_service_date:
        raise _invalid("date", _("The disposal date is before the in-service date."))
    price = ZERO if scrap else _money(price or 0, "price", allow_zero=True)
    if price > 0:
        _check_accounts(asset.entity_id, counterpart_account=counterpart_account)
    if scrap and not reason.strip():
        raise _invalid("reason", _("Give the reason of the scrapping."))
    _catch_up(asset, date)
    cumulative = accumulated(asset)
    nbv = asset.gross - cumulative
    cat = asset.category
    lines = []
    if cumulative > 0:
        lines.append(acc.LineIn(account=cat.depreciation_account, debit=cumulative))
    if nbv > 0:
        lines.append(acc.LineIn(account=cat.disposal_expense_account, debit=nbv))
    lines.append(acc.LineIn(account=cat.asset_account, credit=asset.gross))
    if price > 0:
        lines += [acc.LineIn(account=counterpart_account, debit=price),
                  acc.LineIn(account=cat.disposal_income_account, credit=price)]
    label = _("Scrapping — %(asset)s") if scrap else _("Sale — %(asset)s")
    entry = acc.post_entry(actor=None, entity_id=asset.entity_id, journal_code=S.journal_code(asset.entity_id),
                           date=date, label=label % {"asset": str(asset)}, lines=lines, reference=asset.number,
                           source="fixed_assets", source_ref=f"disposal:{asset.pk}")
    asset.state = Asset.State.SCRAPPED if scrap else Asset.State.DISPOSED
    asset.disposal_date, asset.disposal_price, asset.disposal_reason = date, price, reason.strip()
    asset.disposal_result, asset.disposal_entry = price - nbv, entry.number or ""
    asset.updated_by = actor
    asset.save()
    audit.log(actor=actor, action="fixed_assets.disposed", obj=asset, entity_id=asset.entity_id,
              data={"price": str(price), "result": str(asset.disposal_result)})
    events.emit(events.DISPOSED, entity_id=asset.entity_id, asset_id=str(asset.pk), scrap=scrap, price=str(price),
                result=str(asset.disposal_result))
    return asset


# ---------- inventory (RG08) ----------

@transaction.atomic
def open_inventory(*, actor, entity_id: int, name: str, date: dt.date, location: str = "") -> Inventory:
    ensure_perm(actor, P.INVENTORY, entity_id=entity_id)
    if not name.strip():
        raise _invalid("name", _("Give the inventory a name."))
    inv = Inventory.objects.create(entity_id=entity_id, name=name.strip(), date=date, location=location.strip(),
                                   created_by=actor, updated_by=actor)
    assets = Asset.objects.filter(entity_id=entity_id, state=Asset.State.IN_SERVICE)
    if inv.location:
        assets = assets.filter(location__icontains=inv.location)
    Count.objects.bulk_create([Count(entity_id=entity_id, inventory=inv, asset=a) for a in assets])
    audit.log(actor=actor, action="fixed_assets.inventory_opened", obj=inv, entity_id=entity_id)
    return inv


def record_count(*, actor, count: Count, status: str, location_seen: str = "", note: str = "") -> Count:
    ensure_perm(actor, P.INVENTORY, entity_id=count.entity_id)
    state = Inventory.objects.filter(pk=count.inventory_id).values_list("state", flat=True).first()
    if state != Inventory.State.OPEN:
        raise InvalidTransition(state, "count")
    if status not in Count.Status.values or status == Count.Status.PENDING:
        raise _invalid("status", _("Choose found, damaged or missing."))
    count.status, count.location_seen, count.note = status, location_seen.strip(), note.strip()
    count.counted_at, count.updated_by = timezone.now(), actor
    count.save()
    return count


@transaction.atomic
def close_inventory(*, actor, inventory: Inventory) -> Inventory:
    ensure_perm(actor, P.INVENTORY, entity_id=inventory.entity_id)
    inventory = Inventory.objects.select_for_update().get(pk=inventory.pk)
    if inventory.state != Inventory.State.OPEN:
        raise InvalidTransition(inventory.state, "close")
    inventory.counts.filter(status=Count.Status.PENDING).update(status=Count.Status.MISSING)
    for c in inventory.counts.exclude(location_seen="").select_related("asset"):
        if c.asset.location != c.location_seen:
            c.asset.location = c.location_seen
            c.asset.save(update_fields=["location", "updated_at"])
    inventory.state, inventory.closed_at = Inventory.State.CLOSED, timezone.now()
    inventory.save(update_fields=["state", "closed_at", "updated_at"])
    missing = inventory.counts.filter(status=Count.Status.MISSING).count()
    audit.log(actor=actor, action="fixed_assets.inventory_closed", obj=inventory, entity_id=inventory.entity_id,
              data={"missing": missing})
    events.emit(events.INVENTORY_CLOSED, entity_id=inventory.entity_id, inventory_id=str(inventory.pk),
                missing=missing)
    return inventory


# ---------- reports ----------

def register(entity_id: int, year: int) -> dict:
    """Public interface, R01 — per category: gross value, accumulated depreciation, net book value, and the
    depreciation of the year (posted and still planned)."""
    rows: dict[str, dict] = {}
    for a in Asset.objects.filter(entity_id=entity_id, state=Asset.State.IN_SERVICE).select_related("category"):
        r = rows.setdefault(a.category.code, {"category": a.category.label(), "assets": 0, "gross": ZERO,
                                              "accumulated": ZERO, "posted": ZERO, "planned": ZERO})
        r["assets"] += 1
        r["gross"] += a.gross
        r["accumulated"] += accumulated(a)
    for line in DepreciationLine.objects.filter(entity_id=entity_id, year=year,
                                                asset__state=Asset.State.IN_SERVICE).select_related("asset__category"):
        r = rows.get(line.asset.category.code)
        if r is not None:
            r["posted" if line.state == DepreciationLine.State.POSTED else "planned"] += line.amount
    for r in rows.values():
        r["book_value"] = r["gross"] - r["accumulated"]
    return {"year": year, "rows": list(rows.values())}
