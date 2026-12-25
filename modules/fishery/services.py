"""Rules of module 84 (RG01–RG10)."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.db import transaction
from django.db.models import F, Q, Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting
from omni.vertical import bill, emit, payload, require, stock_move

from .models import Catch, ClosedSeason, FeedLog, FirstSale, Licence, Quota, Sampling, Stocking, Trip, WaterReading

M = "fishery"
ZERO = Decimal("0")


def _p(key, e):
    return get_setting(M, key, entity=e)


# ── Aquaculture ─────────────────────────────────────────────────────────────────────────────────
def biomass_kg(st: Stocking) -> Decimal:
    return (Decimal(st.count) * st.avg_g / 1000).quantize(Decimal("0.001"))


def validate_stocking(st: Stocking) -> None:
    """RG01 one growing lot per unit; the initial biomass respects the unit's maximum density."""
    if st.pk:
        return
    require(not Stocking.objects.filter(unit=st.unit, status="growing").exists(), "RG01",
            _("The unit already holds a growing lot."), "unit")
    st.count, st.avg_g = st.initial_count, st.initial_avg_g
    require(biomass_kg(st) <= st.unit.volume_m3 * st.unit.max_density_kg_m3, "RG01", _("Density too high."))


@transaction.atomic
def sample(st: Stocking, actor, data) -> Sampling:
    """F02 sampling updates average weight and count (mortality); RG02 alert when the biomass exceeds
    P01 % of the unit's capacity (thinning or harvest needed)."""
    ensure_perm(actor, f"{M}.change_stocking", entity_id=st.entity_id)
    st = Stocking.objects.select_for_update().get(pk=st.pk)
    smp = Sampling.objects.create(entity_id=st.entity_id, stocking=st, date=data.get("date") or timezone.localdate(),
                                  fish_weighed=int(data["fish_weighed"]), total_g=Decimal(str(data["total_g"])),
                                  dead=int(data.get("dead", 0)), created_by=actor)
    require(smp.dead <= st.count, "RG02", _("More dead fish than present."), "dead")
    st.count -= smp.dead
    st.avg_g = (smp.total_g / smp.fish_weighed).quantize(Decimal("0.01"))
    st.save(update_fields=["count", "avg_g"])
    cap = st.unit.volume_m3 * st.unit.max_density_kg_m3
    if biomass_kg(st) * 100 >= cap * Decimal(str(_p("density.alert_rate", st.entity_id))):
        emit("fishery.unit.density_alert", payload(st, actor, biomass=str(biomass_kg(st))))
    return smp


@transaction.atomic
def feed(st: Stocking, actor, data) -> FeedLog:
    """F03 feed from stock; RG03 daily ration capped at P02 % of the biomass."""
    ensure_perm(actor, f"{M}.change_stocking", entity_id=st.entity_id)
    from modules.products.models import Product
    prod = Product.objects.get(pk=data["product_id"], entity_id=st.entity_id)
    qty = Decimal(str(data["quantity_kg"]))
    require(qty <= biomass_kg(st) * Decimal(str(_p("feed.max_rate", st.entity_id))) / 100, "RG03",
            _("Ration above %(r)s %% of the biomass.") % {"r": _p("feed.max_rate", st.entity_id)}, "quantity_kg")
    stock_move(entity_id=st.entity_id, product=prod, quantity=qty, kind="consumption",
               reference=f"{M}.stocking:{st.code}", actor=actor)
    return FeedLog.objects.create(entity_id=st.entity_id, stocking=st, date=data.get("date") or timezone.localdate(),
                                  product=prod, quantity_kg=qty,
                                  cost=qty * Decimal(str(data.get("unit_cost", getattr(prod, "cost", 0) or 0))),
                                  created_by=actor)


def validate_reading(r: WaterReading) -> None:
    """RG04 water quality thresholds (P03 oxygen min, P04 ammonia max, P05 pH range) raise alerts."""
    e, alerts = r.entity_id, []
    if r.oxygen_mg_l is not None and r.oxygen_mg_l < Decimal(str(_p("water.min_oxygen", e))):
        alerts.append("oxygen")
    if r.ammonia_mg_l is not None and r.ammonia_mg_l > Decimal(str(_p("water.max_ammonia", e))):
        alerts.append("ammonia")
    if r.ph is not None and not (Decimal("6.5") <= r.ph <= Decimal("9")):
        alerts.append("ph")
    r.alerts = alerts
    if alerts and not r.pk:
        emit("fishery.water.alert", {"entity_id": e, "unit_id": r.unit_id, "alerts": alerts})


def harvest(st: Stocking, actor, data) -> Stocking:
    """F04 harvest: weight recorded, the lot closes (partial harvests keep it open)."""
    ensure_perm(actor, f"{M}.change_stocking", entity_id=st.entity_id)
    kg = Decimal(str(data["weight_kg"]))
    count = int(data.get("count", 0))
    Stocking.objects.filter(pk=st.pk).update(harvested_kg=F("harvested_kg") + kg, count=max(st.count - count, 0))
    st.refresh_from_db()
    if data.get("final", True):
        from .workflows import stocking_flow
        st = stocking_flow.run(st, "close", actor=actor)
    return st


def stocking_report(st: Stocking, actor=None, data=None) -> dict:
    """R01 survival, FCR, cost per kg."""
    feed = st.feeds.aggregate(q=Sum("quantity_kg"), c=Sum("cost"))
    gain = st.harvested_kg + biomass_kg(st) - Decimal(st.initial_count) * st.initial_avg_g / 1000
    cost = st.fingerling_cost + (feed["c"] or ZERO)
    produced = st.harvested_kg + biomass_kg(st)
    return {"survival_pct": round(st.count * 100 / st.initial_count, 1) if st.status == "growing" else None,
            "biomass_kg": biomass_kg(st), "fcr": ((feed["q"] or ZERO) / gain).quantize(Decimal("0.01")) if gain > 0 else None,
            "cost": cost, "cost_per_kg": (cost / produced).quantize(Decimal("1")) if produced else None}


# ── Capture fisheries ───────────────────────────────────────────────────────────────────────────
def validate_trip(t: Trip) -> None:
    """RG05 departure only with a licence valid that day, for the gear and zone declared."""
    if t.pk:
        return
    day = t.departed_at.date()
    lic = Licence.objects.filter(vessel=t.vessel, valid_from__lte=day, valid_to__gte=day)
    require(lic.exists(), "RG05", _("No valid licence for this vessel."), "vessel")
    require(lic.filter(gear__icontains=t.gear, zone__icontains=t.zone).exists(), "RG05",
            _("Gear or zone not covered by the licence."))


def validate_catch(c: Catch) -> None:
    """RG06 no catch of a species during its closed season; RG07 annual quota (vessel, or fleet) not exceeded."""
    if c.pk:
        return
    day = c.trip.departed_at.date()
    closed = ClosedSeason.objects.filter(entity_id=c.entity_id, start__lte=day, end__gte=day) \
        .filter(Q(species=c.species) | Q(species__isnull=True))
    require(not closed.exists(), "RG06", _("Closed season (biological rest) for %(s)s.") % {"s": c.species.name})
    for q in Quota.objects.filter(entity_id=c.entity_id, species=c.species, year=day.year) \
            .filter(Q(vessel=c.trip.vessel) | Q(vessel__isnull=True)):
        qs = Catch.objects.filter(species=c.species, trip__departed_at__year=day.year)
        if q.vessel_id:
            qs = qs.filter(trip__vessel=q.vessel)
        used = (qs.aggregate(s=Sum("weight_kg"))["s"] or ZERO) + c.weight_kg
        require(used <= q.tonnes * 1000, "RG07", _("Quota of %(t)s t for %(s)s exceeded.")
                % {"t": q.tonnes, "s": c.species.name}, "weight_kg")


def guard_land(t: Trip, actor, data) -> None:
    """RG08 the logbook is filled before landing (P06)."""
    if _p("logbook.required", t.entity_id):
        require(t.catches.exists(), "RG08", _("Fill in the logbook (catches) before landing."))
    t.returned_at = timezone.now()


@transaction.atomic
def first_sale(c: Catch, actor, data) -> FirstSale:
    """F07 RG09 first sale of the landed catch, invoiced (module 17); cannot exceed the catch."""
    ensure_perm(actor, f"{M}.sell_catch", entity_id=c.entity_id)
    c = Catch.objects.select_for_update().get(pk=c.pk)
    require(c.trip.status == "landed", "RG09", _("Land the catch first."))
    kg, price = Decimal(str(data["weight_kg"])), Decimal(str(data["price_kg"]))
    require(0 < kg <= c.weight_kg - c.sold_kg, "RG09", _("Only %(k)s kg left.") % {"k": c.weight_kg - c.sold_kg})
    from modules.contacts.models import Contact
    buyer = Contact.objects.get(pk=data["buyer_id"])
    inv = bill(entity_id=c.entity_id, customer=buyer, actor=actor, origin=f"{M}:trip:{c.trip_id}", lines=[
        {"label": f"{c.species.name} ({c.species.code})", "quantity": kg, "unit_price": price, "tax_rate": 0}])
    Catch.objects.filter(pk=c.pk).update(sold_kg=F("sold_kg") + kg, revenue=F("revenue") + kg * price)
    return FirstSale.objects.create(entity_id=c.entity_id, catch=c, buyer=buyer, weight_kg=kg, price_kg=price,
                                    invoice_number=inv.number, created_by=actor)


def landings(*, entity_id: int, year: int) -> list[dict]:
    """R02 landings per species (statistics for the fisheries administration) with quota use."""
    out = []
    for row in Catch.objects.filter(entity_id=entity_id, trip__departed_at__year=year).values(
            "species__code", "species__name", "species_id").annotate(kg=Sum("weight_kg"), value=Sum("revenue")):
        q = Quota.objects.filter(entity_id=entity_id, species_id=row["species_id"], year=year,
                                 vessel__isnull=True).first()
        out.append({"species": row["species__code"], "name": row["species__name"], "kg": row["kg"],
                    "value": row["value"], "quota_used_pct": (row["kg"] / (q.tonnes * 10)).quantize(Decimal("0.1"))
                    if q else None})
    return out
