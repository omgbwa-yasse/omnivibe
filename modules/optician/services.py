"""Rules of module 108 (RG01–RG06)."""
from __future__ import annotations

from decimal import Decimal

from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.settings import get_setting
from omni.vertical import add_months, bill, require, stock_move

from .models import EyePrescription, OpticalOrder, OrderLine

M = "optician"
Q = Decimal("0.25")


def _p(key, entity_id):
    return get_setting(M, key, entity=entity_id)


def validate_prescription(p: EyePrescription) -> None:
    """RG01 dioptres from −30 to +30 by 0.25 steps; axis 0–180, given with a cylinder; addition 0.75–4."""
    for side in ("od", "og"):
        for f in ("sphere", "cylinder", "addition"):
            v = getattr(p, f"{side}_{f}")
            if v is not None:
                require(-30 <= v <= 30 and v % Q == 0, "RG01", _("Dioptres go by 0.25 between −30 and +30."),
                        f"{side}_{f}")
        add = getattr(p, f"{side}_addition")
        require(add is None or Decimal("0.75") <= add <= 4, "RG01", _("Addition between 0.75 and 4."),
                f"{side}_addition")
        axis, cyl = getattr(p, f"{side}_axis"), getattr(p, f"{side}_cylinder")
        require(axis is None or 0 <= axis <= 180, "RG01", _("The axis is between 0 and 180°."), f"{side}_axis")
        require(not cyl or axis is not None, "RG01", _("Give the axis of the cylinder."), f"{side}_axis")
    require(p.date <= timezone.localdate(), "RG01", _("Date in the future."), "date")


def validate_line(line: OrderLine) -> None:
    require(line.order.status == "draft", "RG03", _("The order is sent: lines are fixed."))
    if not line.unit_price and line.product_id:
        line.unit_price = line.product.sale_price


def _total(o: OpticalOrder) -> Decimal:
    t = sum((x.amount for x in o.lines.all()), Decimal("0"))
    OpticalOrder.objects.filter(pk=o.pk).update(total=t)
    o.total = t
    return t


def guard_order(o: OpticalOrder, actor, data) -> None:
    """RG02 lenses need a prescription still valid (P02 months); RG04 insurer amount ≤ total."""
    require(o.lines.exists(), "RG03", _("The order is empty."))
    if o.lines.filter(kind__in=("lens", "contact")).exists():
        p = o.prescription
        require(p is not None, "RG02", _("Lenses are made from a prescription."), "prescription")
        months = int(_p("prescription.validity_months", o.entity_id))
        require(add_months(p.date, months) >= timezone.localdate(), "RG02",
                _("The prescription is older than %(m)s months.") % {"m": months}, "prescription")
    total = _total(o)
    require(o.insurer_amount <= total and (not o.insurer_amount or o.insurer_id), "RG04",
            _("The insurer amount needs an insurer and cannot exceed the total."), "insurer_amount")
    require(o.deposit <= total, "RG04", _("The deposit exceeds the total."), "deposit")


def effect_deliver(o: OpticalOrder, actor, data) -> None:
    """RG05 frames and stocked items leave the stock; RG06 bill: insurer share to the insurer, the rest
    (minus the deposit already paid, shown on the invoice) to the customer."""
    for line in o.lines.filter(product__isnull=False, stock_move_id__isnull=True).select_related("product"):
        if line.product.kind == "product":
            m = stock_move(entity_id=o.entity_id, product=line.product, quantity=line.quantity, kind="issue",
                           reference=f"{M}:{o.number}", actor=actor)
            OrderLine.objects.filter(pk=line.pk).update(stock_move_id=m.pk)
    total = _total(o)
    rate = _p("invoice.tax_rate", o.entity_id)
    factor = (total - o.insurer_amount) / total if total else Decimal("0")
    if factor:
        o.invoice = bill(entity_id=o.entity_id, customer=o.customer, actor=actor, origin=f"{M}.order:{o.pk}",
                         lines=[{"label": x.description, "quantity": x.quantity,
                                 "unit_price": (x.unit_price * factor).quantize(Decimal("0.01")), "tax_rate": rate,
                                 **({"product": x.product} if x.product_id else {})} for x in o.lines.all()])
    if o.insurer_amount:
        bill(entity_id=o.entity_id, customer=o.insurer, actor=actor, origin=f"{M}.order:{o.pk}:insurer",
             lines=[{"label": _("Optical cover, order %(n)s") % {"n": o.number}, "quantity": 1,
                     "unit_price": o.insurer_amount, "tax_rate": rate}])


def to_chase(*, entity_id: int) -> list[dict]:
    """R01 orders at the laboratory past their promised date."""
    today = timezone.localdate()
    return [{"number": o.number, "customer": str(o.customer), "promised_on": o.promised_on.isoformat()}
            for o in OpticalOrder.objects.filter(entity_id=entity_id, status="ordered", promised_on__lt=today)]
