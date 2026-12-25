"""Rules of module 82 (RG01–RG09)."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.db import transaction
from django.db.models import F, Sum
from django.utils.translation import gettext as _

from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting
from omni.vertical import assign_number, bill, require, stock_move

from .models import CropCycle, HarvestLot, InputUse, LotSale, Operation

M = "farming"
ZERO = Decimal("0")


def _p(key, e):
    return get_setting(M, key, entity=e)


def validate_cycle(c: CropCycle) -> None:
    """RG01 the sown area fits in the plot, together with the other cycles of the season;
    RG02 rotation: same botanical family on the same plot in consecutive seasons is refused (P01)."""
    if c.status != "planned":
        return
    used = CropCycle.objects.filter(plot=c.plot, season=c.season).exclude(pk=c.pk).exclude(status="failed") \
        .aggregate(s=Sum("area_ha"))["s"] or ZERO
    require(used + c.area_ha <= c.plot.area_ha, "RG01", _("Plot area exceeded (%(f)s ha free).")
            % {"f": c.plot.area_ha - used}, "area_ha")
    if _p("rotation.enforce", c.entity_id) and c.crop.family and not c.crop.perennial:
        prev = CropCycle.objects.filter(plot=c.plot, season__end__lt=c.season.start).exclude(pk=c.pk) \
            .order_by("-season__end").select_related("crop").first()
        require(not prev or prev.crop.family != c.crop.family, "RG02",
                _("Rotation: %(f)s grew here last season.") % {"f": c.crop.family}, "crop")


def guard_sow(c: CropCycle, actor, data) -> None:
    c.sown_on = dt.date.fromisoformat(data["date"]) if data.get("date") else c.season.start


@transaction.atomic
def add_input(op: Operation, actor, data) -> InputUse:
    """F03 RG03 inputs are consumed from stock; RG04 on an organic plot only allowed inputs;
    RG05 the operation is on a growing (or planned for sowing) cycle."""
    ensure_perm(actor, f"{M}.change_operation", entity_id=op.entity_id)
    from modules.products.models import Product
    prod = Product.objects.get(pk=data["product_id"], entity_id=op.entity_id)
    use = InputUse(entity_id=op.entity_id, operation=op, product=prod, quantity=Decimal(str(data["quantity"])),
                   unit_cost=Decimal(str(data.get("unit_cost", getattr(prod, "cost", 0) or 0))),
                   preharvest_days=int(data.get("preharvest_days", 0)), reentry_hours=int(data.get("reentry_hours", 0)),
                   organic_allowed=bool(data.get("organic_allowed", True)), created_by=actor)
    require(op.cycle.status in ("planned", "growing"), "RG05", _("The cycle is closed."))
    if op.cycle.plot.organic:
        require(use.organic_allowed, "RG04", _("Input not allowed on an organic plot."))
    if _p("stock.consume_inputs", op.entity_id):
        stock_move(entity_id=op.entity_id, product=prod, quantity=use.quantity, kind="consumption",
                   reference=f"{M}.cycle:{op.cycle_id}", actor=actor)
    use.save()
    return use


def safe_harvest_date(c: CropCycle) -> dt.date | None:
    """Earliest harvest date allowed by the pre-harvest intervals of the products applied."""
    dates = [u.operation.date + dt.timedelta(days=u.preharvest_days)
             for u in InputUse.objects.filter(operation__cycle=c, preharvest_days__gt=0).select_related("operation")]
    return max(dates) if dates else None


@transaction.atomic
def harvest(c: CropCycle, actor, data) -> HarvestLot:
    """F04 RG06 no harvest before the pre-harvest interval of the last treatment; RG07 a lot number per
    harvest, optionally put into stock."""
    ensure_perm(actor, f"{M}.harvest_cropcycle", entity_id=c.entity_id)
    require(c.status == "growing", "RG07", _("The cycle is not growing."))
    date = dt.date.fromisoformat(data["date"])
    safe = safe_harvest_date(c)
    require(not safe or date >= safe, "RG06", _("Pre-harvest interval: not before %(d)s.") % {"d": safe}, "date")
    lot = HarvestLot(entity_id=c.entity_id, cycle=c, date=date, quantity=Decimal(str(data["quantity"])),
                     grade=data.get("grade", ""), product_id=data.get("product_id"), created_by=actor)
    assign_number(lot, module=M, setting="numbering.lot_pattern", name="lot", on=date)
    lot.save()
    if lot.product_id:
        stock_move(entity_id=c.entity_id, product=lot.product, quantity=lot.quantity, kind="receipt",
                   reference=f"{M}.lot:{lot.number}", actor=actor)
    return lot


@transaction.atomic
def sell_lot(lot: HarvestLot, actor, data) -> LotSale:
    """F05 RG08 sales cannot exceed the lot; invoiced through module 17 with the lot number (traceability)."""
    ensure_perm(actor, f"{M}.sell_harvestlot", entity_id=lot.entity_id)
    lot = HarvestLot.objects.select_for_update().get(pk=lot.pk)
    qty, price = Decimal(str(data["quantity"])), Decimal(str(data["unit_price"]))
    require(0 < qty <= lot.quantity - lot.sold, "RG08", _("Only %(q)s left in the lot.") % {"q": lot.quantity - lot.sold})
    from modules.contacts.models import Contact
    buyer = Contact.objects.get(pk=data["buyer_id"])
    inv = bill(entity_id=lot.entity_id, customer=buyer, actor=actor, origin=f"{M}:{lot.number}", lines=[
        {"label": _("%(c)s — lot %(n)s") % {"c": lot.cycle.crop.name, "n": lot.number}, "quantity": qty,
         "unit_price": price, "tax_rate": Decimal(str(_p("sales.tax_rate", lot.entity_id)))}])
    HarvestLot.objects.filter(pk=lot.pk).update(sold=F("sold") + qty, revenue=F("revenue") + qty * price)
    return LotSale.objects.create(entity_id=lot.entity_id, lot=lot, buyer=buyer, quantity=qty, unit_price=price,
                                  invoice_number=inv.number, created_by=actor)


def cycle_margin(c: CropCycle, actor=None, data=None) -> dict:
    """R01 cost, yield and margin per hectare (RG09: yield gap vs expected)."""
    ops = c.operations.aggregate(l=Sum("labour_cost"), m=Sum("machine_cost"))
    inputs = sum((u.quantity * u.unit_cost for u in InputUse.objects.filter(operation__cycle=c)), ZERO)
    cost = (ops["l"] or ZERO) + (ops["m"] or ZERO) + inputs
    qty = c.lots.aggregate(s=Sum("quantity"))["s"] or ZERO
    revenue = c.lots.aggregate(s=Sum("revenue"))["s"] or ZERO
    ha = c.area_ha or Decimal(1)
    return {"cost": cost, "cost_per_ha": (cost / ha).quantize(Decimal("1")), "yield_per_ha": (qty / ha).quantize(Decimal("0.01")),
            "expected_per_ha": c.expected_yield, "revenue": revenue, "margin": revenue - cost,
            "yield_gap_pct": ((qty / ha - c.expected_yield) / c.expected_yield * 100).quantize(Decimal("0.1"))
            if c.expected_yield else None}


def traceability(lot: HarvestLot, actor=None, data=None) -> dict:
    """R02 lot sheet: plot, crop, every operation and input with dates, buyers."""
    c = lot.cycle
    return {"lot": lot.number, "plot": c.plot.code, "crop": c.crop.name, "variety": c.variety, "sown_on": c.sown_on,
            "operations": [{"date": o.date, "type": o.type.name, "operator": o.operator,
                            "inputs": [{"product": str(u.product), "quantity": u.quantity,
                                        "preharvest_days": u.preharvest_days} for u in o.inputs.all()]}
                           for o in c.operations.order_by("date").select_related("type")],
            "buyers": [{"buyer": str(s.buyer), "quantity": s.quantity, "invoice": s.invoice_number}
                       for s in lot.sales.all()]}
