"""Rules of module 52 (RG01–RG06)."""
from __future__ import annotations

from decimal import Decimal

from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.settings import get_setting
from omni.vertical import add_months, bill, require, stock_move

from .models import Animal, Vaccination, Visit, VisitLine

M = "veterinary"


def _p(key, entity_id):
    return get_setting(M, key, entity=entity_id)


def validate_animal(a: Animal) -> None:
    """RG01 microchip: 15 digits (ISO 11784); RG06 no new care for a deceased animal."""
    require(not a.microchip or (a.microchip.isdigit() and len(a.microchip) == 15), "RG01",
            _("A microchip number has 15 digits."), "microchip")
    require(not a.birth_date or a.birth_date <= timezone.localdate(), "RG01", _("Birth date in the future."),
            "birth_date")


def validate_visit(v: Visit) -> None:
    require(v.animal.deceased_on is None, "RG06", _("This animal is deceased."), "animal")


def validate_line(line: VisitLine) -> None:
    require(line.visit.status == "open", "RG02", _("The consultation is closed."))
    if not line.unit_price and line.product_id:
        line.unit_price = line.product.sale_price


def validate_vaccination(vac: Vaccination) -> None:
    """RG04 next booster = date + interval."""
    validate_visit(Visit(animal=vac.animal))
    vac.next_due = add_months(vac.date, vac.booster_months) if vac.booster_months else None


def guard_close(v: Visit, actor, data) -> None:
    """RG03 closing needs a diagnosis; the consultation fee P02 is added if no line."""
    require(bool(v.diagnosis.strip()), "RG03", _("Enter the diagnosis before closing."), "diagnosis")
    fee = Decimal(str(_p("consultation.fee", v.entity_id)))
    if fee and not v.lines.exists():
        VisitLine.objects.create(entity_id=v.entity_id, visit=v, description=_("Consultation"), unit_price=fee)


def effect_close(v: Visit, actor, data) -> None:
    """RG05 medicines leave the stock (module 19); weight recorded on the animal; billing to the owner."""
    for line in v.lines.filter(product__isnull=False, stock_move_id__isnull=True).select_related("product"):
        if line.product.kind == "product":
            m = stock_move(entity_id=v.entity_id, product=line.product, quantity=line.quantity, kind="issue",
                           reference=f"{M}:{v.number}", actor=actor)
            VisitLine.objects.filter(pk=line.pk).update(stock_move_id=m.pk)
    if v.weight:
        Animal.objects.filter(pk=v.animal_id).update(weight=v.weight)
    v.total = sum((x.amount for x in v.lines.all()), Decimal("0"))
    v.invoice = bill(entity_id=v.entity_id, customer=v.animal.owner, actor=actor, origin=f"{M}.visit:{v.pk}",
                     lines=[{"label": f"{x.description} — {v.animal.name}", "quantity": x.quantity,
                             "unit_price": x.unit_price, "tax_rate": _p("invoice.tax_rate", v.entity_id),
                             **({"product": x.product} if x.product_id else {})} for x in v.lines.all()])


def boosters_due(*, entity_id: int, within_days: int = 30) -> list[dict]:
    """R01 vaccination boosters due (for owner reminders)."""
    limit = timezone.localdate() + timezone.timedelta(days=within_days)
    return [{"animal": str(x.animal), "owner": str(x.animal.owner), "vaccine": x.vaccine,
             "due": x.next_due.isoformat()}
            for x in Vaccination.objects.filter(entity_id=entity_id, next_due__lte=limit,
                                                animal__deceased_on__isnull=True).select_related("animal__owner")]


def history(a: Animal, actor=None, data=None) -> dict:
    """R02 medical history of an animal."""
    return {"animal": str(a), "owner": str(a.owner),
            "visits": [{"number": v.number, "date": v.date.isoformat(), "diagnosis": v.diagnosis}
                       for v in a.visits.exclude(status="cancelled")],
            "vaccinations": [{"vaccine": x.vaccine, "date": x.date.isoformat(),
                              "next": x.next_due.isoformat() if x.next_due else None} for x in a.vaccinations.all()]}
