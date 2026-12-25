"""Rules of module 41 (RG01–RG09)."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.settings import get_setting
from omni.vertical import bill, require, stock_move

from .models import ControlledRegister, Dispensation, DispensationLine, Medicine, Prescription, PrescriptionLine

M = "pharmacy"
CENT = Decimal("0.01")


def _p(key, entity_id):
    return get_setting(M, key, entity=entity_id)


def validate_prescription(rx: Prescription) -> None:
    """RG06 a prescription is accepted while valid (P02 days); a coverage needs an insurer."""
    days = int(_p("prescription.validity_days", rx.entity_id))
    require(rx.prescribed_on <= timezone.localdate(), "RG06", _("The prescription date is in the future."),
            "prescribed_on")
    require(rx.prescribed_on + dt.timedelta(days=days) >= timezone.localdate(), "RG06",
            _("This prescription is older than %(d)s days.") % {"d": days}, "prescribed_on")
    require(not rx.coverage_percent or rx.insurer_id, "RG06", _("Choose the insurer of this coverage."), "insurer")


def validate_prescription_line(line: PrescriptionLine) -> None:
    require(line.prescription.status in ("received", "partial"), "RG05", _("The prescription is closed."))
    require(line.quantity > 0, "RG05", _("The quantity must be positive."), "quantity")


def validate_line(line: DispensationLine) -> None:
    """RG01/RG02 prescription-only and controlled drugs need a prescription; RG05 not more than prescribed."""
    d = line.dispensation
    require(d.status == "draft", "RG07", _("The dispensation is closed."))
    med = line.medicine
    if med.prescription_required or med.controlled:
        require(d.prescription_id is not None, "RG01", _("%(m)s is dispensed on prescription only.") % {"m": med},
                "medicine")
    if d.prescription_id:
        pl = d.prescription.lines.filter(medicine=med).first()
        require(pl is not None, "RG05", _("This medicine is not on the prescription."), "medicine")
        require(line.quantity <= pl.quantity - pl.dispensed, "RG05",
                _("Only %(n)s left to dispense on this prescription.") % {"n": pl.quantity - pl.dispensed},
                "quantity")
    if not line.unit_price:
        line.unit_price = med.product.sale_price


def fefo(entity_id: int, med: Medicine, quantity: Decimal) -> list[tuple]:
    """RG03/RG04 lots to use, first expiring first out, never an expired lot; refuses if stock is short."""
    from modules.stock.models import Quant  # public read model of module 19
    today = timezone.localdate()
    quants = (Quant.objects.filter(entity_id=entity_id, product_id=med.product_id, quantity__gt=0,
                                   lot__isnull=False)
              .exclude(lot__expiry_date__lt=today).select_related("lot").order_by("lot__expiry_date", "id"))
    picks, left = [], quantity
    for q in quants:
        if left <= 0:
            break
        take = min(q.quantity, left)
        picks.append((q.lot, take))
        left -= take
    require(left <= 0, "RG04", _("Not enough unexpired stock of %(m)s.") % {"m": med}, "quantity")
    return picks


def guard_dispense(d: Dispensation, actor, data) -> None:
    require(d.lines.exists(), "RG07", _("Nothing to dispense."))
    if any(x.medicine.controlled for x in d.lines.select_related("medicine")):
        require(d.patient_id is not None or d.prescription_id is not None, "RG02",
                _("A controlled drug needs the patient."))


def effect_dispense(d: Dispensation, actor, data) -> None:
    """RG03 lots out of stock (module 19), RG02 controlled register, RG05 prescription follow-up, RG08 billing."""
    rx = d.prescription
    patient = d.patient or (rx.patient if rx else None)
    for line in d.lines.select_related("medicine__product"):
        used = []
        for lot, qty in fefo(d.entity_id, line.medicine, line.quantity):
            stock_move(entity_id=d.entity_id, product=line.medicine.product, quantity=qty, kind="issue", lot=lot,
                       reference=f"{M}:{d.number}", actor=actor)
            used.append({"lot": lot.code, "expiry": lot.expiry_date.isoformat() if lot.expiry_date else None,
                         "quantity": str(qty)})
            if line.medicine.controlled:
                ControlledRegister.objects.create(
                    entity_id=d.entity_id, date=d.date, medicine=line.medicine, lot=lot.code, quantity=qty,
                    patient=patient, prescriber=rx.prescriber if rx else "", created_by=actor,
                    prescription_number=rx.number if rx else "", dispensation_number=d.number)
        DispensationLine.objects.filter(pk=line.pk).update(lots=used)
        if rx:
            pl = rx.lines.get(medicine=line.medicine)
            PrescriptionLine.objects.filter(pk=pl.pk).update(dispensed=pl.dispensed + line.quantity)
    if rx:
        lines = list(rx.lines.all())
        done = all(x.dispensed >= x.quantity for x in lines)
        Prescription.objects.filter(pk=rx.pk).update(status="dispensed" if done else "partial")
    total = sum((x.amount for x in d.lines.all()), Decimal("0"))
    cov = rx.coverage_percent if rx and rx.insurer_id else Decimal("0")
    d.total, d.insurer_share = total, (total * cov / 100).quantize(CENT)
    rate = _p("invoice.tax_rate", d.entity_id)
    factor = (Decimal("100") - cov) / 100
    if patient and factor and total:
        d.invoice = bill(entity_id=d.entity_id, customer=patient, actor=actor, origin=f"{M}.dispensation:{d.pk}",
                         lines=[{"label": str(x.medicine), "quantity": x.quantity,
                                 "unit_price": (x.unit_price * factor).quantize(CENT), "tax_rate": rate,
                                 "product": x.medicine.product} for x in d.lines.select_related("medicine")])
    if d.insurer_share:
        bill(entity_id=d.entity_id, customer=rx.insurer, actor=actor, origin=f"{M}.dispensation:{d.pk}:insurer",
             lines=[{"label": _("Coverage of dispensation %(n)s, prescription %(r)s") % {
                 "n": d.number, "r": rx.number}, "quantity": 1, "unit_price": d.insurer_share, "tax_rate": rate}])


def expiring(*, entity_id: int, within_days: int | None = None) -> list[dict]:
    """R01 lots in stock that expire within P03 days (or already expired), to return or destroy."""
    from modules.stock.models import Quant
    days = within_days if within_days is not None else int(_p("expiry.alert_days", entity_id))
    limit = timezone.localdate() + dt.timedelta(days=days)
    rows = (Quant.objects.filter(entity_id=entity_id, quantity__gt=0, lot__expiry_date__lte=limit)
            .select_related("lot", "product").order_by("lot__expiry_date"))
    today = timezone.localdate()
    return [{"product": str(q.product), "lot": q.lot.code, "expiry": q.lot.expiry_date.isoformat(),
             "quantity": str(q.quantity), "expired": q.lot.expiry_date < today} for q in rows]


def remaining(rx: Prescription, actor=None, data=None) -> dict:
    """R02 what is left to dispense on a prescription."""
    return {"number": rx.number, "lines": [{"medicine": str(x.medicine), "prescribed": str(x.quantity),
                                            "dispensed": str(x.dispensed), "left": str(x.quantity - x.dispensed)}
                                           for x in rx.lines.select_related("medicine__product")]}


