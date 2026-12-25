"""Rules of module 63 (RG01–RG21, docs/02-fonctionnalites.md §2.4). One function per activity or guard."""

from __future__ import annotations

import datetime as dt
import math
from decimal import ROUND_HALF_UP, Decimal

from django.apps import apps
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.settings import get_setting
from omni.vertical import BusinessRuleError, assign_number, bill, emit, payload, require

from .models import (
    AdditionalDriver,
    Agreement,
    BranchRoute,
    Category,
    Damage,
    Deposit,
    Downtime,
    Driver,
    DurationBand,
    Extension,
    FleetVehicle,
    RentalExtra,
    Reservation,
    Season,
    TrafficFine,
    VehicleDocument,
)

M = "vehicle_rental"
ZERO = Decimal("0")
CENT = Decimal("0.01")


def _p(key, entity_id):
    return get_setting(M, key, entity=entity_id)


def _d(value) -> Decimal:
    return Decimal(str(value or 0))


def _dt(value):
    if not value:
        return None
    if isinstance(value, dt.datetime):
        return value
    v = dt.datetime.fromisoformat(str(value))
    return timezone.make_aware(v) if timezone.is_naive(v) else v


def _date(value):
    if not value or isinstance(value, dt.date):
        return value
    return dt.date.fromisoformat(str(value)[:10])


# ── RG01 Availability ─────────────────────────────────────────────────────────────────────────


def overlapping(vehicle_id, start, end, *, exclude_res=None, exclude_agr=None) -> bool:
    """RG01 a vehicle is never booked twice on overlapping periods, nor during a downtime."""
    res = Reservation.objects.filter(
        vehicle_id=vehicle_id, status__in=["pending", "confirmed"], start__lt=end, end__gt=start
    )
    agr = Agreement.objects.filter(
        vehicle_id=vehicle_id, status__in=["draft", "open"], planned_start__lt=end, planned_end__gt=start
    )
    down = Downtime.objects.filter(vehicle_id=vehicle_id, status="open", starts_at__lt=end).filter(
        Q(expected_end__isnull=True) | Q(expected_end__gte=start.date())
    )
    if exclude_res:
        res = res.exclude(pk=exclude_res)
    if exclude_agr:
        agr = agr.exclude(pk=exclude_agr)
    return res.exists() or agr.exists() or down.exists()


def available_vehicles(*, entity_id: int, category_id: int, start, end, branch_id=None) -> list[FleetVehicle]:
    """Free vehicles of a category on a period; those of the pick-up branch first."""
    qs = FleetVehicle.objects.filter(
        entity_id=entity_id, category_id=category_id, status__in=["available", "rented", "transfer"],
        archived_at__isnull=True,
    )
    free = [v for v in qs if not overlapping(v.pk, start, end)]
    return sorted(free, key=lambda v: (v.branch_id != branch_id, v.plate)) if branch_id else free


# ── RG08–RG10 Pricing ─────────────────────────────────────────────────────────────────────────


def rental_days(start, end, entity_id) -> int:
    """RG03 days = ⌈(duration − grace hours) / 24 h⌉, at least 1."""
    hours = (end - start).total_seconds() / 3600
    grace = int(_p("return.grace_hours", entity_id))
    return max(1, math.ceil(max(hours - grace, 0) / 24)) if hours > 24 else 1


def day_rate(category: Category, day: dt.date) -> Decimal:
    """RG08 daily rate of a day: category rate × multiplier of the active season containing it."""
    season = (
        Season.objects.filter(entity_id=category.entity_id, is_active=True, starts_on__lte=day, ends_on__gte=day)
        .order_by("-multiplier")
        .first()
    )
    rate = category.daily_rate * (season.multiplier if season else Decimal("100")) / 100
    return rate.quantize(CENT, ROUND_HALF_UP)


def rental_price(category: Category, start, days: int) -> Decimal:
    """RG08 sum of the day rates, less the discount of the longest duration band reached."""
    first = timezone.localtime(start).date()
    total = sum((day_rate(category, first + dt.timedelta(days=i)) for i in range(days)), ZERO)
    band = (
        DurationBand.objects.filter(entity_id=category.entity_id, is_active=True, min_days__lte=days)
        .order_by("-min_days")
        .first()
    )
    if band and band.discount:
        total = total * (100 - band.discount) / 100
    return total.quantize(CENT, ROUND_HALF_UP)


def option_amount(extra, days: int, quantity: int = 1, unit_price=None) -> Decimal:
    """RG09 per day (capped at `max_days`) or per rental."""
    price = extra.price if unit_price is None else _d(unit_price)
    if extra.pricing == "per_day":
        days = min(days, extra.max_days) if extra.max_days else days
        return (price * days * quantity).quantize(CENT)
    return (price * quantity).quantize(CENT)


def one_way_fee(entity_id: int, branch_out_id, branch_in_id) -> Decimal:
    """RG10 a different return branch needs an active route; its fee is charged."""
    if not branch_out_id or not branch_in_id or branch_out_id == branch_in_id:
        return ZERO
    route = BranchRoute.objects.filter(
        entity_id=entity_id, origin_id=branch_out_id, destination_id=branch_in_id, is_active=True
    ).first()
    require(route is not None, "RG10", _("One-way rental not allowed between these branches."), "branch_in")
    return route.fee


def quote(*, category: Category, start, end, extras=(), branch_out_id=None, branch_in_id=None) -> dict:
    """F04 price shown before booking: rental, options, one-way fee, deposit and excess."""
    days = rental_days(start, end, category.entity_id)
    rental = rental_price(category, start, days)
    options = sum((option_amount(x, days) for x in extras), ZERO)
    fee = one_way_fee(category.entity_id, branch_out_id, branch_in_id)
    excess = min([category.excess, *[x.excess_after for x in extras if x.excess_after is not None]])
    return {"days": days, "rental": rental, "options": options, "one_way_fee": fee,
            "total": rental + options + fee, "deposit": category.deposit, "excess": excess}


# ── RG02, RG11 Drivers ────────────────────────────────────────────────────────────────────────


def check_driver(driver: Driver, category: Category, start, end, *, field: str = "driver") -> None:
    """RG02 licence valid until the return, driver old enough; RG11 not refused, licence held long enough."""
    require(not driver.blacklisted, "RG11", _("This driver is refused: %(r)s") % {"r": driver.blacklist_reason},
            field)
    require(driver.licence_expires >= end.date(), "RG02", _("The driving licence expires before the return."), field)
    day = timezone.localtime(start).date() if timezone.is_aware(start) else start.date()
    born = driver.birth_date
    age = day.year - born.year - ((day.month, day.day) < (born.month, born.day))
    require(age >= category.min_driver_age, "RG02", _("The driver is too young for this category."), field)
    years = category.min_licence_years
    if years is None:
        years = int(_p("driver.min_licence_years", category.entity_id))
    if years and driver.licence_issued:
        held = (day - driver.licence_issued).days / 365.25
        require(held >= years, "RG11", _("Licence held for less than %(n)s year(s).") % {"n": years}, field)


def validate_driver(d: Driver) -> None:
    require(d.licence_expires >= timezone.localdate() or d.pk is not None, "RG02",
            _("The driving licence has expired."), "licence_expires")
    if d.licence_issued:
        require(d.licence_issued > d.birth_date, "RG02", _("Licence issued before birth."), "licence_issued")


def refuse_driver(d: Driver, actor, data) -> Driver:
    """RG11 put a driver on the refusal list (reason required)."""
    reason = (data.get("reason") or "").strip()
    require(bool(reason), "RG11", _("A reason is required."), "reason")
    d.blacklisted, d.blacklist_reason = True, reason
    d.save(update_fields=["blacklisted", "blacklist_reason", "updated_at"])
    return d


def reinstate_driver(d: Driver, actor, data) -> Driver:
    d.blacklisted, d.blacklist_reason = False, ""
    d.save(update_fields=["blacklisted", "blacklist_reason", "updated_at"])
    return d


def _driver_from(data, *, entity_id, customer_id, actor) -> Driver | None:
    """Driver chosen by id, or created from the counter fields (name, birth date, licence)."""
    if data.get("driver_id"):
        return Driver.objects.get(pk=data["driver_id"], entity_id=entity_id)
    if not data.get("licence_number"):
        return None
    found = Driver.objects.filter(entity_id=entity_id, licence_number=data["licence_number"]).first()
    if found:
        return found
    d = Driver(
        entity_id=entity_id, contact_id=customer_id, full_name=data.get("driver_name", ""),
        birth_date=_date(data.get("driver_birth_date")), licence_number=data["licence_number"],
        licence_expires=_date(data.get("licence_expires")), licence_issued=_date(data.get("licence_issued")),
        created_by=actor,
    )
    d.full_clean(exclude=["contact"])
    d.save()
    return d


# ── Reservations ──────────────────────────────────────────────────────────────────────────────


def validate_reservation(r: Reservation) -> None:
    """RG01 vehicle of the category and free; RG10 one-way route; price quoted (without options)."""
    if r.vehicle_id:
        require(r.vehicle.category_id == r.category_id, "RG01", _("The vehicle is not of this category."), "vehicle")
        require(not overlapping(r.vehicle_id, r.start, r.end, exclude_res=r.pk), "RG01",
                _("The vehicle is already booked on this period."), "vehicle")
    if r.start and r.end and r.end > r.start:
        q = quote(category=r.category, start=r.start, end=r.end, branch_out_id=r.branch_out_id,
                  branch_in_id=r.branch_in_id)
        r.quoted_amount = q["total"]


def guard_confirm(r: Reservation, actor, data) -> None:
    """RG01 confirmation assigns a free vehicle of the category (pick-up branch first); RG11 driver checked."""
    if not r.vehicle_id:
        free = available_vehicles(entity_id=r.entity_id, category_id=r.category_id, start=r.start, end=r.end,
                                  branch_id=r.branch_out_id)
        require(bool(free), "RG01", _("No vehicle of this category is free on this period."))
        r.vehicle = free[0]
    if r.driver_id:
        check_driver(r.driver, r.category, r.start, r.end)
    q = quote(category=r.category, start=r.start, end=r.end, extras=list(r.extras.all()),
              branch_out_id=r.branch_out_id, branch_in_id=r.branch_in_id)
    r.quoted_amount = q["total"]


def convert(r: Reservation, actor, data) -> None:
    """A confirmed reservation becomes a draft agreement; its options follow (driver given now if unknown)."""
    given = {"driver_id": data.get("driver_id"), "driver_name": data.get("driver_name", ""),
             "driver_birth_date": data.get("driver_birth_date"), "licence_number": data.get("licence_number", ""),
             "licence_expires": data.get("licence_expires"), "licence_issued": data.get("licence_issued")}
    driver = r.driver or _driver_from(given, entity_id=r.entity_id, customer_id=r.customer_id, actor=actor)
    a = Agreement(
        entity_id=r.entity_id, reservation=r, customer_id=r.customer_id, vehicle_id=r.vehicle_id, driver=driver,
        branch_out_id=r.branch_out_id, branch_in_id=r.branch_in_id, planned_start=r.start, planned_end=r.end,
        created_by=actor, driver_name=given["driver_name"], driver_birth_date=_date(given["driver_birth_date"]),
        licence_number=given["licence_number"], licence_expires=_date(given["licence_expires"]),
    )
    _snapshot_driver(a)
    a.full_clean(exclude=["number", "reservation"])
    validate_agreement(a)
    assign_number(a, module=M, setting="numbering.agreement_pattern", name="agreement")
    a.save()
    days = rental_days(r.start, r.end, r.entity_id)
    for x in r.extras.all():
        RentalExtra.objects.create(entity_id=r.entity_id, agreement=a, extra=x, unit_price=x.price,
                                   amount=option_amount(x, days), created_by=actor)


# ── Agreements ────────────────────────────────────────────────────────────────────────────────


def _snapshot_driver(a: Agreement) -> None:
    if a.driver_id:
        d = a.driver
        a.driver_name, a.driver_birth_date = d.full_name, d.birth_date
        a.licence_number, a.licence_expires = d.licence_number, d.licence_expires


def validate_agreement(a: Agreement) -> None:
    """RG02/RG11 driver; RG01 vehicle free; RG10 route."""
    _snapshot_driver(a)
    require(a.planned_end > a.planned_start, "RG01", _("The return must follow the pick-up."), "planned_end")
    if a.driver_id:
        check_driver(a.driver, a.vehicle.category, a.planned_start, a.planned_end)
    else:
        require(a.licence_expires >= a.planned_end.date(), "RG02",
                _("The driving licence expires before the return."), "licence_expires")
        start = a.planned_start.date()
        born = a.driver_birth_date
        age = start.year - born.year - ((start.month, start.day) < (born.month, born.day))
        require(age >= a.vehicle.category.min_driver_age, "RG02", _("The driver is too young for this category."),
                "driver_birth_date")
    require(not overlapping(a.vehicle_id, a.planned_start, a.planned_end, exclude_agr=a.pk,
                            exclude_res=a.reservation_id), "RG01", _("The vehicle is not free."), "vehicle")
    one_way_fee(a.entity_id, a.branch_out_id, a.branch_in_id)


def validate_additional(x: AdditionalDriver) -> None:
    a = x.agreement
    require(a.status in ("draft", "open"), "RG11", _("The agreement is closed."))
    require(x.driver_id != a.driver_id, "RG11", _("This is already the main driver."), "driver")
    check_driver(x.driver, a.vehicle.category, a.planned_start, a.planned_end)


def validate_option(o: RentalExtra) -> None:
    require(o.agreement.status in ("draft", "open"), "RG09", _("The agreement is closed."))
    if not o.unit_price:
        o.unit_price = o.extra.price
    if o.extra.quantity is not None:
        busy = RentalExtra.objects.filter(extra=o.extra, agreement__status__in=["draft", "open"]).exclude(pk=o.pk)
        used = sum(x.quantity for x in busy)
        require(used + o.quantity <= o.extra.quantity, "RG09", _("Not enough units of this option left."),
                "quantity")


def documents_valid(vehicle: FleetVehicle, until: dt.date) -> list[str]:
    """RG12 kinds whose latest document ends before `until` (insurance always checked)."""
    missing = []
    for kind in ("insurance", "inspection"):
        last = VehicleDocument.objects.filter(vehicle=vehicle, kind=kind).order_by("-valid_until").first()
        if kind == "insurance" and last is None and vehicle.insurance_until:
            if vehicle.insurance_until < until:
                missing.append(kind)
            continue
        if last is None:
            if kind == "insurance":
                missing.append(kind)
            continue
        if last.valid_until < until:
            missing.append(kind)
    return missing


def guard_open(a: Agreement, actor, data) -> None:
    """RG05 signed check-out, vehicle available; RG12 documents; RG19 service; RG13 deposit taken."""
    insp = a.inspections.filter(kind="out", signed_by_customer=True).first()
    require(insp is not None, "RG05", _("A check-out inspection signed by the customer is required."))
    require(a.vehicle.status == "available", "RG05", _("The vehicle is not available."))
    if a.branch_out_id and a.vehicle.branch_id:
        require(a.vehicle.branch_id == a.branch_out_id, "RG17", _("The vehicle is at another branch."))
    if _p("documents.block_expired", a.entity_id):
        missing = documents_valid(a.vehicle, a.planned_end.date())
        require(not missing, "RG12", _("Vehicle documents not valid until the return: %(k)s")
                % {"k": ", ".join(missing)})
    if _p("service.block_when_due", a.entity_id) and a.vehicle.next_service_km:
        require(insp.km < a.vehicle.next_service_km, "RG19", _("The vehicle is due for service."))
    cat = a.vehicle.category
    a.out_at, a.km_out, a.fuel_out = timezone.now(), insp.km, insp.fuel_eighths
    a.daily_rate = day_rate(cat, timezone.localdate())
    a.excess = min([cat.excess, *[o.extra.excess_after for o in a.options.select_related("extra")
                                  if o.extra.excess_after is not None]])
    a.deposit = cat.deposit
    FleetVehicle.objects.filter(pk=a.vehicle_id).update(status="rented")


def effect_open(a: Agreement, actor, data) -> None:
    if a.deposit and not Deposit.objects.filter(agreement=a).exists():
        Deposit.objects.create(entity_id=a.entity_id, agreement=a, amount=a.deposit,
                               method=data.get("deposit_method") or _p("deposit.default_method", a.entity_id),
                               reference=data.get("deposit_reference", ""), created_by=actor)


def price(a: Agreement, *, in_at, km_in: int, fuel_in: int, damages: Decimal) -> dict:
    """RG03 days; RG08 rental; RG09 options; RG04 extra km beyond the allowance; RG06 missing fuel (P03);
    RG14 new damages capped by the excess."""
    cat = a.vehicle.category
    days = rental_days(a.out_at, in_at, a.entity_id)
    driven = km_in - a.km_out
    extra_km = max(0, driven - cat.km_per_day * days)
    fuel = max(0, a.fuel_out - fuel_in) * _d(_p("fuel.price_per_eighth", a.entity_id))
    charged = damages if _p("damages.charge_beyond_excess", a.entity_id) or not a.excess else min(damages, a.excess)
    options = sum((option_amount(o.extra, days, o.quantity, o.unit_price) for o in a.options.select_related(
        "extra")), ZERO)
    return {"days": days, "extra_km": extra_km, "rental": rental_price(cat, a.out_at, days), "options": options,
            "km": cat.extra_km_rate * extra_km, "fuel": fuel, "damages": charged,
            "extras": cat.extra_km_rate * extra_km + fuel + charged}


def guard_return(a: Agreement, actor, data) -> None:
    """F09 check-in: price, damages recorded, invoice, vehicle back at the return branch."""
    insp = a.inspections.filter(kind="in").first()
    require(insp is not None, "RG04", _("Record the check-in inspection first."))
    require(insp.km >= a.km_out, "RG04", _("The odometer is below its value at check-out."))
    new = [d for d in insp.damages if d.get("new")]
    damages = sum((_d(d.get("cost")) for d in new), ZERO)
    in_at = _dt(data.get("in_at")) or timezone.now()
    p = price(a, in_at=in_at, km_in=insp.km, fuel_in=insp.fuel_eighths, damages=damages)
    a.in_at, a.km_in, a.fuel_in = in_at, insp.km, insp.fuel_eighths
    a.days, a.extra_km, a.rental_amount, a.options_amount = p["days"], p["extra_km"], p["rental"], p["options"]
    a.one_way_fee = one_way_fee(a.entity_id, a.branch_out_id, a.branch_in_id)
    a.extras_amount = p["extras"]
    for o in a.options.select_related("extra"):
        RentalExtra.objects.filter(pk=o.pk).update(amount=option_amount(o.extra, a.days, o.quantity, o.unit_price))
    left = p["damages"]
    for d in new:
        cost = _d(d.get("cost"))
        share = min(cost, left)
        left -= share
        Damage.objects.create(entity_id=a.entity_id, vehicle_id=a.vehicle_id, agreement=a, zone=d.get("zone", ""),
                              description=d.get("description", ""), cost=cost, charged_amount=share,
                              status="charged" if share else "open", created_by=actor)
    rate = _p("invoice.tax_rate", a.entity_id)
    lines = [{"label": _("Rental %(p)s — %(d)s day(s)") % {"p": a.vehicle.plate, "d": a.days}, "quantity": 1,
              "unit_price": a.rental_amount, "tax_rate": rate}]
    for o in a.options.select_related("extra"):
        lines.append({"label": str(o.extra), "quantity": 1, "unit_price": option_amount(
            o.extra, a.days, o.quantity, o.unit_price), "tax_rate": rate})
    if a.one_way_fee:
        lines.append({"label": _("One-way fee"), "quantity": 1, "unit_price": a.one_way_fee, "tax_rate": rate})
    if a.extras_amount:
        lines.append({"label": _("Extra km, fuel and damages"), "quantity": 1, "unit_price": a.extras_amount,
                      "tax_rate": rate})
    a.invoice = bill(entity_id=a.entity_id, customer=a.customer, lines=lines, actor=actor,
                     origin=f"{M}.agreement:{a.pk}")
    Damage.objects.filter(agreement=a, status="charged", invoice__isnull=True).update(invoice=a.invoice)
    update = {"status": "available", "mileage": insp.km, "fuel_eighths": insp.fuel_eighths}
    if a.branch_in_id:
        update["branch_id"] = a.branch_in_id
    FleetVehicle.objects.filter(pk=a.vehicle_id).update(**update)
    days = int(_p("deposit.release_days", a.entity_id))
    Deposit.objects.filter(agreement=a, status="held").update(release_due=timezone.localdate() + dt.timedelta(days))


def extend(a: Agreement, actor, data) -> Agreement:
    """RG15 extension of an open agreement: later return, vehicle free, licence valid, within P11 days."""
    new_end = _dt(data.get("new_end"))
    require(a.status in ("draft", "open"), "RG15", _("The agreement is closed."))
    require(new_end is not None and new_end > a.planned_end, "RG15", _("The new return must be later."), "new_end")
    limit = int(_p("extension.max_days", a.entity_id))
    require((new_end - a.planned_start).days <= limit or not limit, "RG15",
            _("Longer than %(n)s days: make a new agreement.") % {"n": limit}, "new_end")
    require(not overlapping(a.vehicle_id, a.planned_end, new_end, exclude_agr=a.pk, exclude_res=a.reservation_id),
            "RG15", _("The vehicle is booked after this agreement."), "new_end")
    if a.driver_id:
        check_driver(a.driver, a.vehicle.category, a.planned_start, new_end, field="new_end")
    else:
        require(a.licence_expires >= new_end.date(), "RG02", _("The driving licence expires before the return."),
                "new_end")
    Extension.objects.create(entity_id=a.entity_id, agreement=a, previous_end=a.planned_end, new_end=new_end,
                             reason=data.get("reason", ""), created_by=actor)
    a.planned_end = new_end
    a.save(update_fields=["planned_end", "updated_at"])
    return a


def sign(insp, actor, data):
    """RG05 the customer signs the inspection."""
    if insp.agreement.status not in ("draft", "open"):
        raise BusinessRuleError("RG05", _("The agreement is closed."))
    insp.signed_by_customer = True
    insp.save(update_fields=["signed_by_customer"])
    return insp


def validate_inspection(i) -> None:
    require(i.agreement.status in ("draft", "open"), "RG05", _("The agreement is closed."))
    if i.kind == "in":
        require(i.agreement.status == "open", "RG04", _("The vehicle is not out."))
    if i.pk:
        require(not type(i).objects.filter(pk=i.pk, signed_by_customer=True).exists(), "RG05",
                _("A signed inspection cannot be changed."))


# ── RG14 Damages ──────────────────────────────────────────────────────────────────────────────


def validate_damage(d: Damage) -> None:
    if d.damage_type_id and not d.cost:
        d.cost = d.damage_type.cost
        d.zone = d.zone or d.damage_type.zone
    if d.agreement_id:
        require(d.agreement.vehicle_id == d.vehicle_id, "RG14", _("Another vehicle on this agreement."), "agreement")


def charge_damage(d: Damage, actor, data) -> Damage:
    """RG14 invoice a damage to the renter, within the excess left on the agreement."""
    require(d.status == "open" and d.agreement_id, "RG14", _("Only an open damage of an agreement can be charged."))
    a = d.agreement
    already = sum((x.charged_amount for x in Damage.objects.filter(agreement=a, status="charged")), ZERO)
    cap = None if _p("damages.charge_beyond_excess", a.entity_id) or not a.excess else max(a.excess - already, ZERO)
    amount = d.cost if cap is None else min(d.cost, cap)
    require(amount > 0, "RG14", _("The excess is already fully charged."))
    d.charged_amount = amount
    d.invoice = bill(entity_id=a.entity_id, customer=a.customer, actor=actor, origin=f"{M}.damage:{d.pk}", lines=[{
        "label": _("Damage %(z)s — %(n)s") % {"z": d.zone or d.description, "n": a.number}, "quantity": 1,
        "unit_price": amount, "tax_rate": _p("invoice.tax_rate", a.entity_id)}])
    d.status = "charged"
    d.save()
    emit("vehicle_rental.damage.charged", payload(d, actor, amount=str(amount), agreement=a.number))
    return d


def waive_damage(d: Damage, actor, data) -> Damage:
    reason = (data.get("reason") or "").strip()
    require(bool(reason), "RG14", _("A reason is required."), "reason")
    require(d.status == "open", "RG14", _("Only an open damage can be waived."))
    d.status, d.status_reason = "waived", reason
    d.save(update_fields=["status", "status_reason", "updated_at"])
    return d


def repair_damage(d: Damage, actor, data) -> Damage:
    """Send the damage to the workshop: a downtime opens (and a repair order if 49 is installed)."""
    require(d.status in ("open", "charged"), "RG14", _("The damage is closed."))
    dt_ = start_downtime(d.vehicle, kind="repair", reason=d.description or d.zone or _("Damage repair"), actor=actor)
    d.status, d.repair_ref = "repaired", dt_.garage_order_ref
    d.save(update_fields=["status", "repair_ref", "updated_at"])
    return d


# ── RG13 Deposits ─────────────────────────────────────────────────────────────────────────────


def _open_claims(dep: Deposit) -> bool:
    a = dep.agreement
    return Damage.objects.filter(agreement=a, status="open").exists() or TrafficFine.objects.filter(
        agreement=a, status="received").exists()


def release_deposit(dep: Deposit, actor, data) -> Deposit:
    """RG13 release the whole deposit: agreement returned, nothing left to settle."""
    require(dep.status == "held", "RG13", _("The deposit is not held."))
    require(dep.agreement.status in ("returned", "cancelled"), "RG13", _("The vehicle is not returned."))
    require(not _open_claims(dep), "RG13", _("Damages or fines are still to settle on this agreement."))
    dep.status, dep.closed_at = "released", timezone.now()
    dep.save(update_fields=["status", "closed_at", "updated_at"])
    emit("vehicle_rental.deposit.released", payload(dep, actor, amount=str(dep.amount)))
    return dep


def retain_deposit(dep: Deposit, actor, data) -> Deposit:
    """RG13 keep all or part of the deposit, with the reason; never more than held."""
    require(dep.status == "held", "RG13", _("The deposit is not held."))
    amount = _d(data.get("amount")) or dep.amount
    reason = (data.get("reason") or "").strip()
    require(bool(reason), "RG13", _("A reason is required."), "reason")
    require(ZERO < amount <= dep.amount, "RG13", _("At most the amount held."), "amount")
    dep.retained_amount, dep.status, dep.status_reason, dep.closed_at = amount, "retained", reason, timezone.now()
    dep.save(update_fields=["retained_amount", "status", "status_reason", "closed_at", "updated_at"])
    return dep


# ── RG16 Traffic fines ────────────────────────────────────────────────────────────────────────


def agreement_at(vehicle_id, when) -> Agreement | None:
    return (
        Agreement.objects.filter(vehicle_id=vehicle_id, out_at__lte=when, status__in=["open", "returned"])
        .filter(Q(in_at__isnull=True) | Q(in_at__gte=when))
        .order_by("-out_at")
        .first()
    )


def validate_fine(f: TrafficFine) -> None:
    """RG16 the fine is matched to the agreement running at the offence time."""
    f.agreement = agreement_at(f.vehicle_id, f.offence_at)


def guard_recharge(f: TrafficFine, actor, data) -> None:
    """RG16 recharge = fine + handling fee (P09), invoiced to the renter."""
    require(f.agreement_id is not None, "RG16", _("No rental at the time of the offence: the company pays."))
    a = f.agreement
    f.admin_fee = _d(_p("fines.admin_fee", f.entity_id))
    rate = _p("invoice.tax_rate", f.entity_id)
    f.invoice = bill(entity_id=f.entity_id, customer=a.customer, actor=actor, origin=f"{M}.fine:{f.pk}", lines=[
        {"label": _("Traffic fine %(r)s (%(n)s)") % {"r": f.reference, "n": a.number}, "quantity": 1,
         "unit_price": f.amount, "tax_rate": 0},
        {"label": _("Fine handling fee"), "quantity": 1, "unit_price": f.admin_fee, "tax_rate": rate}])


def guard_designate(f: TrafficFine, actor, data) -> None:
    require(f.agreement_id is not None, "RG16", _("No rental at the time of the offence."))


# ── RG17 Transfers ────────────────────────────────────────────────────────────────────────────


def validate_transfer(t) -> None:
    v = t.vehicle
    if v.branch_id:
        require(v.branch_id == t.origin_id, "RG17", _("The vehicle is not at this branch."), "origin")


def guard_depart(t, actor, data) -> None:
    require(t.vehicle.status == "available", "RG17", _("The vehicle is not available."))
    t.departed_at, t.km_out = timezone.now(), t.vehicle.mileage
    FleetVehicle.objects.filter(pk=t.vehicle_id).update(status="transfer")


def guard_arrive(t, actor, data) -> None:
    km = int(data.get("km") or t.vehicle.mileage)
    require(km >= (t.km_out or 0), "RG17", _("The odometer is below its value at departure."), "km")
    t.arrived_at, t.km_in = timezone.now(), km
    FleetVehicle.objects.filter(pk=t.vehicle_id).update(status="available", branch_id=t.destination_id, mileage=km)


def effect_cancel_transfer(t, actor, data) -> None:
    if t.departed_at:
        FleetVehicle.objects.filter(pk=t.vehicle_id, status="transfer").update(status="available")


# ── RG18 Downtimes and the garage (module 49) ─────────────────────────────────────────────────


def _garage():
    if not apps.is_installed("modules.garage"):
        return None
    from modules.garage import services as garage  # public interface of 49 (open_repair_order)

    return garage


def _fleet_owner(entity_id: int):
    from modules.contacts.models import Contact
    from omni.core.models import Entity

    name = Entity.objects.get(pk=entity_id).name
    return Contact.objects.filter(entity_id=entity_id, name=name).first() or Contact.objects.create(
        entity_id=entity_id, name=name, kind="company")


def start_downtime(vehicle: FleetVehicle, *, kind: str, reason: str, actor, expected_end=None) -> Downtime:
    """RG18 the vehicle leaves the rentable fleet; a repair order opens in 49 when installed (P15)."""
    require(vehicle.status != "rented", "RG18", _("The vehicle is rented: wait for its return."))
    d = Downtime.objects.create(entity_id=vehicle.entity_id, vehicle=vehicle, kind=kind, reason=reason,
                                starts_at=timezone.now(), expected_end=expected_end, created_by=actor)
    garage = _garage()
    if garage and kind in ("service", "repair", "accident") and _p("garage.auto_order", vehicle.entity_id):
        order = garage.open_repair_order(
            entity_id=vehicle.entity_id, plate=vehicle.plate, complaint=reason, mileage=vehicle.mileage,
            owner=_fleet_owner(vehicle.entity_id), make=vehicle.make, source="internal",
            source_ref=f"{M}.downtime:{d.pk}", actor=actor)
        d.garage_order_ref = order.number
        d.save(update_fields=["garage_order_ref"])
    FleetVehicle.objects.filter(pk=vehicle.pk).update(status="maintenance", status_reason=reason)
    emit("vehicle_rental.vehicle.unavailable", payload(vehicle, actor, reason=reason, kind=kind))
    return d


def effect_maintenance(v: FleetVehicle, actor, data) -> None:
    """Fleet transition « maintenance »: the downtime is recorded (and sent to the garage)."""
    start_downtime(v, kind=data.get("kind") or "service", reason=v.status_reason, actor=actor,
                   expected_end=_date(data.get("expected_end")))


def close_downtime(d: Downtime, actor, data) -> Downtime:
    """RG18 the vehicle is back: available again when no other downtime is open."""
    require(d.status == "open", "RG18", _("The downtime is closed."))
    d.status, d.ended_at = "closed", timezone.now()
    d.save(update_fields=["status", "ended_at", "updated_at"])
    v = d.vehicle
    km = data.get("km")
    if km:
        FleetVehicle.objects.filter(pk=v.pk, mileage__lte=int(km)).update(mileage=int(km))
    if d.kind == "service":
        interval = int(_p("service.interval_km", d.entity_id))
        if interval:
            FleetVehicle.objects.filter(pk=v.pk).update(next_service_km=max(int(km or 0), v.mileage) + interval)
    if not Downtime.objects.filter(vehicle=v, status="open").exists():
        FleetVehicle.objects.filter(pk=v.pk, status="maintenance").update(status="available", status_reason="")
        emit("vehicle_rental.vehicle.available", payload(v, actor))
    return d


def effect_release(v: FleetVehicle, actor, data) -> None:
    for d in Downtime.objects.filter(vehicle=v, status="open"):
        Downtime.objects.filter(pk=d.pk).update(status="closed", ended_at=timezone.now())
    v.status_reason = ""


def on_garage_delivered(event: str, data: dict) -> None:
    """49 delivered a repair order opened for a downtime: the vehicle comes back (RG18)."""
    number = data.get("number")
    if not number:
        return
    for d in Downtime.objects.filter(entity_id=data.get("entity_id"), garage_order_ref=number, status="open"):
        close_downtime(d, None, {})


# ── Incidents ─────────────────────────────────────────────────────────────────────────────────


def validate_incident(i) -> None:
    if not i.agreement_id and i.occurred_at:
        i.agreement = agreement_at(i.vehicle_id, i.occurred_at)


def guard_to_insurer(i, actor, data) -> None:
    ref = (data.get("insurer_ref") or i.insurer_ref or "").strip()
    require(bool(ref), "RG18", _("The insurer claim number is required."), "insurer_ref")
    i.insurer_ref = ref
    if i.kind in ("accident", "theft"):
        require(bool(i.police_report), "RG18", _("Attach the police report number first."), "police_report")


def effect_close_incident(i, actor, data) -> None:
    if data.get("insurer_paid"):
        i.insurer_paid = _d(data["insurer_paid"])


# ── Reports and daily task ────────────────────────────────────────────────────────────────────


def utilisation(*, entity_id: int, start, end) -> dict:
    """R01 fleet utilisation: rented days / available days on the period."""
    vehicles = FleetVehicle.objects.filter(entity_id=entity_id).exclude(status="retired").count()
    span = max((end - start).days, 1)
    rented = 0
    for a in Agreement.objects.filter(entity_id=entity_id, out_at__lt=end).filter(
        Q(in_at__isnull=True) | Q(in_at__gt=start)
    ):
        s = max(a.out_at, start)
        e = min(a.in_at or end, end)
        rented += max((e - s).days, 0)
    return {"vehicles": vehicles, "rented_days": rented,
            "rate": round(rented * 100 / (vehicles * span), 1) if vehicles else 0.0}


def revenue(*, entity_id: int, start, end) -> list[dict]:
    """R02 revenue by category on returned agreements: rental, options, extras, per vehicle."""
    out = {}
    for a in Agreement.objects.filter(entity_id=entity_id, status="returned", in_at__gte=start, in_at__lt=end
                                      ).select_related("vehicle__category"):
        row = out.setdefault(a.vehicle.category.name, {"category": a.vehicle.category.name, "agreements": 0,
                                                       "days": 0, "amount": ZERO})
        row["agreements"] += 1
        row["days"] += a.days
        row["amount"] += a.rental_amount + a.options_amount + a.one_way_fee + a.extras_amount
    for row in out.values():
        row["per_day"] = (row["amount"] / row["days"]).quantize(CENT) if row["days"] else ZERO
    return sorted(out.values(), key=lambda r: -r["amount"])


def damage_recovery(*, entity_id: int, start, end) -> dict:
    """R03 share of the damage costs recharged to renters."""
    qs = Damage.objects.filter(entity_id=entity_id, created_at__gte=start, created_at__lt=end)
    cost = sum((d.cost for d in qs), ZERO)
    charged = sum((d.charged_amount for d in qs), ZERO)
    return {"damages": qs.count(), "cost": cost, "charged": charged,
            "rate": round(float(charged * 100 / cost), 1) if cost else 0.0}


def availability(*, entity_id: int, day: dt.date) -> list[dict]:
    """R04 per category: vehicles in service, out, in maintenance, free that day."""
    start = timezone.make_aware(dt.datetime.combine(day, dt.time.min))
    end = start + dt.timedelta(days=1)
    rows = []
    for c in Category.objects.filter(entity_id=entity_id, is_active=True):
        fleet = FleetVehicle.objects.filter(category=c, archived_at__isnull=True).exclude(status="retired")
        busy = [v for v in fleet if overlapping(v.pk, start, end)]
        rows.append({"category": c.name, "fleet": fleet.count(), "busy": len(busy),
                     "maintenance": fleet.filter(status="maintenance").count(),
                     "free": fleet.count() - len(busy)})
    return rows


def daily(entity_id: int) -> dict:
    """Scheduled task: expire pending reservations (P14), alert overdue returns, release due deposits (P08),
    signal services due (RG19)."""
    now = timezone.now()
    out = {"expired": 0, "overdue": 0, "released": 0, "service_due": 0}
    hold = int(_p("reservation.hold_hours", entity_id))
    if hold:
        for r in Reservation.objects.filter(entity_id=entity_id, status="pending",
                                            created_at__lt=now - dt.timedelta(hours=hold)):
            Reservation.objects.filter(pk=r.pk).update(status="cancelled", status_reason=_("Not confirmed in time."))
            out["expired"] += 1
    late = now - dt.timedelta(hours=int(_p("overdue.alert_hours", entity_id)))
    for a in Agreement.objects.filter(entity_id=entity_id, status="open", planned_end__lt=late):
        emit("vehicle_rental.agreement.overdue", payload(a, None, plate=a.vehicle.plate,
                                                         planned_end=a.planned_end.isoformat()))
        out["overdue"] += 1
    for dep in Deposit.objects.filter(entity_id=entity_id, status="held", release_due__lte=timezone.localdate()):
        if not _open_claims(dep):
            dep.status, dep.closed_at = "released", now
            dep.save(update_fields=["status", "closed_at", "updated_at"])
            emit("vehicle_rental.deposit.released", payload(dep, None, amount=str(dep.amount)))
            out["released"] += 1
    for v in FleetVehicle.objects.filter(entity_id=entity_id, next_service_km__isnull=False, status="available"):
        if v.mileage >= v.next_service_km:
            emit("vehicle_rental.service.due", payload(v, None, plate=v.plate, mileage=v.mileage))
            out["service_due"] += 1
    return out
