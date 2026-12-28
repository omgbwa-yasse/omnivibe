"""Rules of module 144 (RG01–RG12): BOM explosion, availability, operations, consumption,
lot traceability, actual cost price, scrap, downtime and OEE. Stock through module 19."""

from __future__ import annotations

import datetime as dt
from decimal import ROUND_HALF_UP, Decimal

from django.db.models import Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting
from omni.vertical import assign_number, require, stock_move

from .models import Bom, BomLine, Downtime, ManufacturingOrder, OrderComponent, ScrapRecord, WorkOrder

M = "manufacturing"
ZERO = Decimal("0")
CENT = Decimal("0.01")
MILLI = Decimal("0.001")


def _p(key, entity_id):
    return get_setting(M, key, entity=entity_id)


def _cost(product) -> Decimal:
    return Decimal(product.purchase_price or 0)


def _available(product) -> Decimal:
    from modules.stock.services import available

    return available(product)


# ── Bills of materials ────────────────────────────────────────────────────────────────────────


def validate_bom_line(line: BomLine) -> None:
    """RG01 a BOM line needs a positive quantity, is not the finished product itself, and only a draft
    BOM can be changed; a sub-assembly must make the component."""
    require(line.quantity > ZERO, "RG01", _("The quantity must be positive."), "quantity")
    require(line.component_id != line.bom.product_id, "RG01", _("A product cannot be its own component."), "component")
    require(line.bom.status == "draft", "RG02", _("Only a draft bill of materials can be changed."))
    if line.sub_bom_id:
        require(
            line.sub_bom.product_id == line.component_id,
            "RG01",
            _("The sub-assembly BOM must make this component."),
            "sub_bom",
        )
        require(not _uses(line.sub_bom, line.bom.pk), "RG01", _("Circular bill of materials."), "sub_bom")


def _uses(bom: Bom, target_pk, depth: int = 0) -> bool:
    if bom.pk == target_pk or depth > 10:
        return True
    return any(
        _uses(sub.sub_bom, target_pk, depth + 1)
        for sub in bom.lines.filter(sub_bom__isnull=False).select_related("sub_bom")
    )


def guard_activate(bom: Bom, actor, data) -> None:
    """RG02 an active BOM has at least one line; one active version per code (others become obsolete)."""
    require(bom.lines.exists(), "RG02", _("The bill of materials has no component."))
    require(bom.quantity > ZERO, "RG02", _("The produced quantity must be positive."))


def explode(bom: Bom, quantity: Decimal) -> list[tuple]:
    """RG03 components needed for `quantity` (expected loss added; sub-assemblies with their own BOM are
    exploded down to raw materials when P03 says so). Returns [(product, quantity)]."""
    factor = Decimal(quantity) / bom.quantity
    out: dict = {}
    explode_subs = _p("bom.explode_subassemblies", bom.entity_id)
    for line in bom.lines.select_related("component", "sub_bom"):
        need = (line.quantity * factor * (1 + line.scrap_rate / 100)).quantize(MILLI, ROUND_HALF_UP)
        if line.sub_bom_id and explode_subs:
            for p, q in explode(line.sub_bom, need):
                out[p] = out.get(p, ZERO) + q
        else:
            out[line.component] = out.get(line.component, ZERO) + need
    return list(out.items())


def bom_cost(bom: Bom, actor=None, data=None) -> dict:
    """R02 standard cost of the BOM quantity: materials at purchase price + operations at hourly cost."""
    materials = sum((_cost(p) * q for p, q in explode(bom, bom.quantity)), ZERO)
    ops = sum(
        (
            ((s.minutes + s.setup_minutes) / 60) * s.workcenter.hourly_cost
            for s in bom.steps.select_related("workcenter")
        ),
        ZERO,
    )
    total = (materials + ops).quantize(CENT)
    return {
        "materials": str(materials.quantize(CENT)),
        "operations": str(ops.quantize(CENT)),
        "total": str(total),
        "unit": str((total / bom.quantity).quantize(CENT)),
    }


# ── Manufacturing orders ──────────────────────────────────────────────────────────────────────


def validate_order(mo: ManufacturingOrder) -> None:
    """RG04 order on an active BOM, positive quantity; frozen once confirmed."""
    require(mo.quantity > ZERO, "RG04", _("The quantity must be positive."), "quantity")
    require(mo.bom.status == "active", "RG04", _("The bill of materials is not active."), "bom")
    if mo.planned_start and mo.planned_end:
        require(mo.planned_end >= mo.planned_start, "RG04", _("The end is before the start."), "planned_end")
    if mo.pk:
        old = ManufacturingOrder.objects.get(pk=mo.pk)
        require(
            old.status == "draft" or (old.bom_id == mo.bom_id and old.quantity == mo.quantity),
            "RG04",
            _("The product and quantity are frozen once the order is confirmed."),
        )


def guard_confirm(mo: ManufacturingOrder, actor, data) -> None:
    """RG05 confirmation explodes the BOM into components and operations; with P02 the components
    must be available in stock."""
    assign_number(mo, module=M, setting="numbering.order_pattern", name="order")
    needs = explode(mo.bom, mo.quantity)
    if _p("order.require_availability", mo.entity_id):
        missing = [f"{p.name} ({_available(p)}/{q})" for p, q in needs if _available(p) < q]
        require(not missing, "RG05", _("Missing components: ") + ", ".join(missing))
    mo.components.all().delete()
    mo.work_orders.all().delete()
    planned = ZERO
    for p, q in needs:
        OrderComponent.objects.create(
            entity_id=mo.entity_id, order=mo, component=p, planned_quantity=q, unit_cost=_cost(p), created_by=actor
        )
        planned += _cost(p) * q
    factor = mo.quantity / mo.bom.quantity
    for step in mo.bom.steps.select_related("workcenter"):
        minutes = (step.minutes * factor + step.setup_minutes).quantize(CENT)
        WorkOrder.objects.create(
            entity_id=mo.entity_id,
            order=mo,
            sequence=step.sequence,
            name=step.name,
            workcenter=step.workcenter,
            planned_minutes=minutes,
            created_by=actor,
        )
        planned += minutes / 60 * step.workcenter.hourly_cost
    mo.planned_cost = planned.quantize(CENT)


def start_work_order(wo: WorkOrder, actor, data) -> dict:
    """A06 start an operation (the order goes to « in progress »); RG06 operations follow their sequence
    when P04 says so."""
    ensure_perm(actor, f"{M}.record_workorder", entity_id=wo.entity_id)
    mo = wo.order
    require(mo.status in ("confirmed", "in_progress"), "RG06", _("The order is not confirmed."))
    require(wo.status == "pending", "RG06", _("This operation has already started."))
    if _p("order.strict_sequence", mo.entity_id):
        require(
            not mo.work_orders.filter(sequence__lt=wo.sequence).exclude(status="done").exists(),
            "RG06",
            _("The previous operations are not finished."),
        )
    wo.status, wo.started_at, wo.operator = "running", timezone.now(), data.get("operator", wo.operator)
    wo.save(update_fields=["status", "started_at", "operator", "updated_at"])
    if mo.status == "confirmed":
        ManufacturingOrder.objects.filter(pk=mo.pk).update(status="in_progress")
    return {"status": wo.status}


def finish_work_order(wo: WorkOrder, actor, data) -> dict:
    """A07 record actual time and quantities of an operation (RG07: time ≥ 0, good + scrap > 0)."""
    ensure_perm(actor, f"{M}.record_workorder", entity_id=wo.entity_id)
    require(wo.status == "running", "RG07", _("The operation is not running."))
    minutes = Decimal(str(data.get("actual_minutes") or 0))
    if not minutes and wo.started_at:
        minutes = Decimal((timezone.now() - wo.started_at).total_seconds() / 60).quantize(CENT)
    good = Decimal(str(data.get("good_quantity", wo.order.quantity)))
    scrap = Decimal(str(data.get("scrap_quantity") or 0))
    require(minutes >= ZERO and good >= ZERO and scrap >= ZERO, "RG07", _("Values must be positive."))
    require(good + scrap > ZERO, "RG07", _("Enter the quantity processed."))
    wo.actual_minutes, wo.good_quantity, wo.scrap_quantity = minutes, good, scrap
    wo.status, wo.finished_at = "done", timezone.now()
    wo.save()
    return {"status": wo.status, "actual_minutes": str(minutes)}


def guard_finish(mo: ManufacturingOrder, actor, data) -> None:
    """RG08 end of production: blocking quality checks passed, operations done (P04), components consumed
    (with their lots for traceability), finished lot received at the actual cost price (RG09)."""
    require(
        not mo.checks.filter(result="fail", point__blocking=True).exists(),
        "RG08",
        _("A blocking quality check failed."),
    )
    if _p("order.strict_sequence", mo.entity_id):
        require(not mo.work_orders.exclude(status="done").exists(), "RG08", _("Some operations are not finished."))
    produced = Decimal(str(data.get("produced_quantity") or 0)) or (
        mo.work_orders.order_by("-sequence").values_list("good_quantity", flat=True).first() or mo.quantity
    )
    require(produced > ZERO, "RG08", _("The produced quantity must be positive."))
    ratio = produced / mo.quantity if _p("order.consume_on_actual", mo.entity_id) else Decimal("1")
    material = ZERO
    ref = f"manufacturing:{mo.pk}"
    for c in mo.components.select_related("component", "lot"):
        qty = c.consumed_quantity or (c.planned_quantity * ratio).quantize(MILLI, ROUND_HALF_UP)
        if qty > ZERO:
            move = stock_move(
                entity_id=mo.entity_id,
                product=c.component,
                quantity=qty,
                kind="consumption",
                reference=ref,
                actor=actor,
                lot=c.lot,
            )
            c.unit_cost = move.unit_cost or _cost(c.component)
        c.consumed_quantity = qty
        c.save(update_fields=["consumed_quantity", "unit_cost", "updated_at"])
        material += qty * c.unit_cost
    labour = sum(
        (wo.actual_minutes / 60 * wo.workcenter.hourly_cost for wo in mo.work_orders.select_related("workcenter")), ZERO
    )
    overhead = Decimal(str(_p("cost.overhead_rate", mo.entity_id) or 0))
    total = (material + labour) * (1 + overhead / 100)
    from modules.stock.services import get_lot

    today = timezone.localdate()
    pattern = _p("lot.pattern", mo.entity_id) or "{NUMBER}"
    code = pattern.replace("{NUMBER}", mo.number or str(mo.pk)).replace("{YYYYMMDD}", f"{today:%Y%m%d}")
    shelf = int(_p("lot.shelf_life_days", mo.entity_id) or 0)
    mo.lot = get_lot(
        mo.entity,
        mo.bom.product,
        code,
        produced_on=today,
        expiry_date=today + dt.timedelta(days=shelf) if shelf else None,
    )
    mo.unit_cost = (total / produced).quantize(CENT)
    stock_move(
        entity_id=mo.entity_id,
        product=mo.bom.product,
        quantity=produced,
        kind="production",
        reference=ref,
        actor=actor,
        lot=mo.lot,
        unit_cost=mo.unit_cost,
    )
    mo.produced_quantity = produced
    mo.scrap_quantity = (mo.scraps.aggregate(s=Sum("quantity"))["s"] or ZERO) + (
        mo.work_orders.aggregate(s=Sum("scrap_quantity"))["s"] or ZERO
    )
    mo.material_cost, mo.labour_cost = material.quantize(CENT), labour.quantize(CENT)
    mo.done_on = today


def guard_cancel(mo: ManufacturingOrder, actor, data) -> None:
    """RG10 an order with a finished operation cannot be cancelled."""
    require(
        not mo.work_orders.filter(status="done").exists(),
        "RG10",
        _("Operations are already recorded: finish the order instead."),
    )


def record_scrap(sc: ScrapRecord) -> None:
    """RG11 scrap of a component or of the product during an order; leaves stock when it is a component."""
    require(sc.quantity > ZERO, "RG11", _("The quantity must be positive."), "quantity")
    require(sc.order.status in ("confirmed", "in_progress"), "RG11", _("The order is not running."))


def variance(mo: ManufacturingOrder, actor=None, data=None) -> dict:
    """R03 planned against actual cost of an order."""
    actual = mo.material_cost + mo.labour_cost
    gap = actual - mo.planned_cost
    pct = (gap / mo.planned_cost * 100).quantize(CENT) if mo.planned_cost else ZERO
    return {
        "planned": str(mo.planned_cost),
        "actual": str(actual),
        "gap": str(gap),
        "gap_percent": str(pct),
        "unit_cost": str(mo.unit_cost),
    }


def trace(mo: ManufacturingOrder, actor=None, data=None) -> dict:
    """R04 traceability: the finished lot and the components (and lots) it was made from."""
    return {
        "lot": mo.lot.code if mo.lot_id else None,
        "product": str(mo.bom.product),
        "components": [
            {"product": str(c.component), "lot": c.lot.code if c.lot_id else None, "quantity": str(c.consumed_quantity)}
            for c in mo.components.select_related("component", "lot")
        ],
    }


def oee(workcenter, start: dt.date, end: dt.date) -> dict:
    """RG12 / R01 OEE = availability × performance × quality over a period.
    availability = (opening time − unplanned downtime) / opening time ;
    performance = planned time of the work done / actual run time ; quality = good / (good + scrap)."""
    days = (end - start).days + 1
    opening = workcenter.hours_per_day * 60 * days
    down = (
        Downtime.objects.filter(workcenter=workcenter, date__range=(start, end), reason__planned=False).aggregate(
            s=Sum("minutes")
        )["s"]
        or ZERO
    )
    done = WorkOrder.objects.filter(workcenter=workcenter, status="done", finished_at__date__range=(start, end))
    agg = done.aggregate(
        p=Sum("planned_minutes"), a=Sum("actual_minutes"), g=Sum("good_quantity"), s=Sum("scrap_quantity")
    )
    run, planned = agg["a"] or ZERO, agg["p"] or ZERO
    good, scrap = agg["g"] or ZERO, agg["s"] or ZERO
    availability = (opening - down) / opening if opening else ZERO
    performance = min(planned / run, Decimal("1")) if run else ZERO
    quality = good / (good + scrap) if good + scrap else ZERO
    pct = lambda v: (v * 100).quantize(Decimal("0.1"))  # noqa: E731
    return {
        "availability": str(pct(availability)),
        "performance": str(pct(performance)),
        "quality": str(pct(quality)),
        "oee": str(pct(availability * performance * quality)),
    }


def workcenter_oee(wc, actor=None, data=None) -> dict:
    data = data or {}
    end = dt.date.fromisoformat(data["end"]) if data.get("end") else timezone.localdate()
    start = dt.date.fromisoformat(data["start"]) if data.get("start") else end - dt.timedelta(days=29)
    return oee(wc, start, end)
