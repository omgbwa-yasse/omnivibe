"""Rules of module 51 (RG01–RG06)."""
from __future__ import annotations

from decimal import Decimal

from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.settings import get_setting
from omni.vertical import add_months, bill, require

from .models import DentalPatient, ToothRecord, TreatmentItem, TreatmentPlan

M = "dental"


def _p(key, entity_id):
    return get_setting(M, key, entity=entity_id)


def valid_fdi(n: int | None) -> bool:
    """RG01 FDI numbering: quadrants 1–4 (teeth 1–8), 5–8 for milk teeth (1–5)."""
    if n is None:
        return True
    q, t = divmod(n, 10)
    return (1 <= q <= 4 and 1 <= t <= 8) or (5 <= q <= 8 and 1 <= t <= 5)


def validate_tooth(r: ToothRecord) -> None:
    require(valid_fdi(r.tooth), "RG01", _("Invalid tooth number (FDI)."), "tooth")


def validate_item(i: TreatmentItem) -> None:
    """RG01 tooth; RG02 the quote is fixed once accepted (prices), care is recorded only after acceptance."""
    require(valid_fdi(i.tooth), "RG01", _("Invalid tooth number (FDI)."), "tooth")
    p = i.plan
    require(p.status in ("draft", "accepted"), "RG02", _("The plan is closed."))
    if p.status == "accepted" and i.pk:
        old = TreatmentItem.objects.get(pk=i.pk)
        require(old.price == i.price and old.procedure == i.procedure, "RG02",
                _("The accepted quote can no longer be changed."))
    if not i.pk:
        require(p.status == "draft", "RG02", _("Add care to a new quote."))
    require(not i.done_on or p.status == "accepted", "RG03", _("The patient must accept the quote first."),
            "done_on")


def _total(p: TreatmentPlan) -> Decimal:
    t = sum((i.price for i in p.items.all()), Decimal("0"))
    TreatmentPlan.objects.filter(pk=p.pk).update(total=t)
    p.total = t
    return t


def guard_accept(p: TreatmentPlan, actor, data) -> None:
    require(p.items.exists(), "RG02", _("The quote is empty."))
    _total(p)


def guard_finish(p: TreatmentPlan, actor, data) -> None:
    """RG04 the plan closes when every item is done."""
    require(not p.items.filter(done_on__isnull=True).exists(), "RG04", _("Some care is not done yet."))


def effect_finish(p: TreatmentPlan, actor, data) -> None:
    """RG05 chart updated from the care; RG06 bill and next check-up (patient rhythm or P02)."""
    pat = p.patient
    for i in p.items.exclude(tooth__isnull=True).exclude(result_state=""):
        ToothRecord.objects.update_or_create(entity_id=p.entity_id, patient=pat, tooth=i.tooth,
                                             defaults={"state": i.result_state})
    p.invoice = bill(entity_id=p.entity_id, customer=pat.contact, actor=actor, origin=f"{M}.plan:{p.pk}",
                     lines=[{"label": f"{i.procedure}" + (f" ({i.tooth})" if i.tooth else ""), "quantity": 1,
                             "unit_price": i.price, "tax_rate": _p("invoice.tax_rate", p.entity_id)}
                            for i in p.items.all()])
    last = max(i.done_on for i in p.items.all())
    months = pat.recall_months or int(_p("recall.months", p.entity_id))
    DentalPatient.objects.filter(pk=pat.pk).update(last_visit=last,
                                                   next_recall=add_months(last, months) if months else None)


def recalls(*, entity_id: int) -> list[dict]:
    """R01 patients due for a check-up."""
    today = timezone.localdate()
    return [{"patient": str(p), "due": p.next_recall.isoformat()}
            for p in DentalPatient.objects.filter(entity_id=entity_id, next_recall__lte=today)]


def chart(p: DentalPatient, actor=None, data=None) -> dict:
    """R02 tooth chart of the patient."""
    return {"patient": str(p), "alerts": p.medical_alerts,
            "teeth": {r.tooth: r.state for r in p.teeth.all()}}
