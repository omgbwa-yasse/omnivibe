"""Rules of module 40 (RG01–RG09)."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.settings import get_setting
from omni.vertical import bill, require

from .models import LabRequest, LabResult

M = "laboratory"


def _p(key, entity_id):
    return get_setting(M, key, entity=entity_id)


def _fmt(v: Decimal | None) -> str:
    return "" if v is None else f"{v.normalize():f}"


def flag_of(r: LabResult) -> str:
    """RG04 flag: below/above the reference range, critical beyond the critical limits, text ≠ expected."""
    t = r.test
    if r.value is not None:
        if (t.critical_low is not None and r.value < t.critical_low) or (
                t.critical_high is not None and r.value > t.critical_high):
            return "C"
        if t.ref_low is not None and r.value < t.ref_low:
            return "L"
        if t.ref_high is not None and r.value > t.ref_high:
            return "H"
        return "N"
    if r.text_value.strip() and t.ref_text:
        return "N" if r.text_value.strip().lower() == t.ref_text.lower() else "A"
    return ""


def validate_result(r: LabResult) -> None:
    """RG01 active test; RG06 results change only before validation; unit, range, price and flag copied."""
    require(r.test.is_active, "RG01", _("This test is no longer offered."), "test")
    require(r.request.status in ("requested", "collected", "analysed"), "RG06",
            _("The report is validated: results can no longer change."))
    require(r.value is None or not r.text_value.strip() or r.test.ref_text, "RG04",
            _("Enter either a value or a text result."), "value")
    t = r.test
    r.unit = t.unit
    r.reference = (f"{_fmt(t.ref_low)} – {_fmt(t.ref_high)}" if t.ref_low is not None or t.ref_high is not None
                   else t.ref_text)
    if not r.pk:
        surcharge = Decimal(str(_p("urgent.surcharge_percent", r.entity_id))) if r.request.priority == "urgent" \
            else Decimal("0")
        r.price = (t.price * (Decimal("100") + surcharge) / Decimal("100")).quantize(Decimal("0.01"))
    r.flag = flag_of(r)


def recompute(req: LabRequest) -> Decimal:
    total = sum((x.price for x in req.results.all()), Decimal("0"))
    LabRequest.objects.filter(pk=req.pk).update(total=total)
    req.total = total
    return total


def guard_collect(req: LabRequest, actor, data) -> None:
    """RG02 a sample is collected only for a request with tests; RG08 results due after the longest turnaround."""
    require(req.results.exists(), "RG02", _("Add at least one test."))
    hours = max(x.test.turnaround_hours for x in req.results.select_related("test"))
    if req.priority == "urgent":
        hours = min(hours, int(_p("urgent.max_hours", req.entity_id)))
    req.collected_at = timezone.now()
    req.due_at = req.collected_at + dt.timedelta(hours=hours)
    recompute(req)


def guard_analysed(req: LabRequest, actor, data) -> None:
    """RG03 every test has a result."""
    missing = [x.test.name for x in req.results.select_related("test") if not x.has_result]
    require(not missing, "RG03", _("Results missing: %(t)s.") % {"t": ", ".join(missing)})


def guard_validate(req: LabRequest, actor, data) -> None:
    """RG05 separation of duties (P03): the biologist does not validate results he entered himself."""
    if _p("validation.separation", req.entity_id):
        authors = {a for x in req.results.all() for a in (x.created_by_id, x.updated_by_id) if a}
        require(actor.pk not in authors, "RG05", _("Results must be validated by another person."))
    req.validated_by = actor
    req.validated_at = timezone.now()


def effect_deliver(req: LabRequest, actor, data) -> None:
    """RG07 delivery of the report bills the tests to the patient (module 17)."""
    recompute(req)
    if req.total:
        rate = _p("invoice.tax_rate", req.entity_id)
        req.invoice = bill(entity_id=req.entity_id, customer=req.patient, actor=actor, origin=f"{M}.request:{req.pk}",
                           lines=[{"label": x.test.name, "quantity": 1, "unit_price": x.price, "tax_rate": rate}
                                  for x in req.results.select_related("test")])


def report(req: LabRequest, actor=None, data=None) -> dict:
    """R01 the results report (only once validated)."""
    require(req.status in ("validated", "delivered"), "RG09", _("The report is not validated yet."))
    return {
        "number": req.number, "patient": str(req.patient), "prescriber": req.prescriber,
        "collected_at": req.collected_at.isoformat() if req.collected_at else None,
        "validated_by": str(req.validated_by) if req.validated_by_id else None,
        "results": [{"test": x.test.name, "value": _fmt(x.value) or x.text_value, "unit": x.unit,
                     "reference": x.reference, "flag": x.flag, "comment": x.comment}
                    for x in req.results.select_related("test")],
        "conclusion": req.conclusion,
    }


def late(*, entity_id: int) -> list[dict]:
    """R02 requests whose results are overdue (turnaround exceeded)."""
    now = timezone.now()
    return [{"number": r.number, "due_at": r.due_at.isoformat(), "priority": r.priority}
            for r in LabRequest.objects.filter(entity_id=entity_id, status__in=("collected", "analysed"),
                                               due_at__lt=now)]
