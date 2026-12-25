"""Rules of module 39 (RG01–RG10)."""
from __future__ import annotations

import re
from decimal import Decimal

from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.settings import get_setting
from omni.vertical import bill, require

from .models import Admission, Bed, Encounter, MedicalAct, Patient, Prescription

M = "hospital"
CENT = Decimal("0.01")


def _p(key, entity_id):
    return get_setting(M, key, entity=entity_id)


def validate_patient(p: Patient) -> None:
    """RG01 birth date not in the future; a coverage needs an insurer."""
    require(p.birth_date <= timezone.localdate(), "RG01", _("The birth date is in the future."), "birth_date")
    require(not p.coverage_percent or p.insurer_id, "RG01", _("Choose the insurer of this coverage."), "insurer")


def validate_admission(a: Admission) -> None:
    """RG03 the bed must be free; RG04 one open admission per patient. The bed is then occupied."""
    if a.pk:
        return
    bed = Bed.objects.select_for_update().get(pk=a.bed_id)
    require(bed.status == "available" and not bed.admissions.filter(status="admitted").exists(), "RG03",
            _("This bed is not available."), "bed")
    require(not Admission.objects.filter(patient_id=a.patient_id, status="admitted").exists(), "RG04",
            _("This patient is already hospitalised."), "patient")
    Bed.objects.filter(pk=bed.pk).update(status="occupied")


def _words(text: str) -> set[str]:
    return {w for w in re.findall(r"\w{4,}", text.lower())}


def validate_prescription(rx: Prescription) -> None:
    """RG05 only on an open consultation; RG06 a medicine matching a known allergy needs an explicit override."""
    require(rx.encounter.status == "open", "RG05", _("The consultation is closed."))
    clash = _words(rx.drug) & _words(rx.encounter.patient.allergies)
    require(not clash or rx.allergy_override, "RG06",
            _("Known allergy of the patient: %(w)s. Confirm the risk to prescribe.") % {"w": ", ".join(sorted(clash))},
            "drug")


def validate_act(act: MedicalAct) -> None:
    """RG07 acts change only before billing; price from the catalogue item by default."""
    parent = act.encounter or act.admission
    require(parent is not None, "RG07", _("Link the act to a consultation or an admission."))
    require(parent.status in ("open", "closed", "admitted", "discharged"), "RG07", _("Already billed."))
    if not act.unit_price and act.product_id:
        act.unit_price = act.product.sale_price
    if not act.date:
        act.date = timezone.localdate()


def recompute(obj) -> Decimal:
    total = sum((a.amount for a in obj.acts.all()), Decimal("0"))
    type(obj).objects.filter(pk=obj.pk).update(total=total)
    obj.total = total
    return total


def guard_close(e: Encounter, actor, data) -> None:
    """RG02 a consultation closes only with a diagnosis; RG08 the consultation fee (P05) is added if missing."""
    require(bool(e.diagnosis.strip()), "RG02", _("Enter the diagnosis before closing."), "diagnosis")
    fee = Decimal(str(_p("consultation.fee", e.entity_id)))
    if fee and not e.acts.filter(kind="consultation").exists():
        MedicalAct.objects.create(entity_id=e.entity_id, encounter=e, kind="consultation", date=e.date,
                                  description=_("Consultation"), unit_price=fee, performed_by=e.practitioner)
    recompute(e)


def effect_discharge(a: Admission, actor, data) -> None:
    """RG09 discharge: stay billed per night at the ward rate (P04 by default); the bed goes to cleaning."""
    a.discharged_on = timezone.localdate()
    nights = max((a.discharged_on - a.admitted_on).days, 1)
    rate = a.bed.ward.day_rate or Decimal(str(_p("stay.day_rate", a.entity_id)))
    if rate and not a.acts.filter(kind="stay").exists():
        MedicalAct.objects.create(entity_id=a.entity_id, admission=a, kind="stay", date=a.discharged_on,
                                  description=_("Stay in %(ward)s") % {"ward": a.bed.ward}, quantity=nights,
                                  unit_price=rate)
    Bed.objects.filter(pk=a.bed_id).update(status="cleaning" if _p("beds.cleaning_required", a.entity_id)
                                           else "available")
    recompute(a)


def effect_cancel_admission(a: Admission, actor, data) -> None:
    Bed.objects.filter(pk=a.bed_id, status="occupied").update(status="available")


def _bill(obj, actor) -> None:
    """RG10 split of the bill: the insurer pays its coverage, the patient the rest (module 17)."""
    total = recompute(obj)
    p = obj.patient
    cov = p.coverage_percent if p.insurer_id else Decimal("0")
    rate = _p("invoice.tax_rate", obj.entity_id)
    factor = (Decimal("100") - cov) / Decimal("100")
    obj.insurer_share = (total * cov / Decimal("100")).quantize(CENT)
    origin = f"{M}.{obj._meta.model_name}:{obj.pk}"
    if factor:
        obj.invoice = bill(entity_id=obj.entity_id, customer=p.contact, actor=actor, origin=origin,
                           lines=[{"label": a.description, "quantity": a.quantity,
                                   "unit_price": (a.unit_price * factor).quantize(CENT), "tax_rate": rate}
                                  for a in obj.acts.all()])
    if obj.insurer_share:
        bill(entity_id=obj.entity_id, customer=p.insurer, actor=actor, origin=f"{origin}:insurer",
             lines=[{"label": _("Coverage %(n)s — patient %(p)s, policy %(pol)s") % {
                 "n": obj.number, "p": p.number, "pol": p.policy_number}, "quantity": 1,
                 "unit_price": obj.insurer_share, "tax_rate": rate}])


def guard_bill(obj, actor, data) -> None:
    require(obj.acts.exists(), "RG10", _("Nothing to bill."))


def effect_bill(obj, actor, data) -> None:
    _bill(obj, actor)


def patient_record(p: Patient, actor=None, data=None) -> dict:
    """R01 medical record summary: consultations, prescriptions and stays."""
    return {
        "patient": str(p), "allergies": p.allergies, "blood_group": p.blood_group,
        "encounters": [{"number": e.number, "date": e.date.isoformat(), "diagnosis": e.diagnosis,
                        "icd10": e.icd10, "prescriptions": [f"{r.drug} — {r.dosage}" for r in e.prescriptions.all()]}
                       for e in p.encounters.exclude(status="cancelled").prefetch_related("prescriptions")],
        "admissions": [{"number": a.number, "from": a.admitted_on.isoformat(),
                        "to": a.discharged_on.isoformat() if a.discharged_on else None, "bed": str(a.bed)}
                       for a in p.admissions.exclude(status="cancelled").select_related("bed__ward")],
    }


def occupancy(*, entity_id: int) -> list[dict]:
    """R02 bed occupancy per ward."""
    out = []
    for bed_ward in {b.ward for b in Bed.objects.filter(entity_id=entity_id, archived_at__isnull=True)
                     .select_related("ward")}:
        beds = bed_ward.beds.filter(archived_at__isnull=True)
        n, busy = beds.count(), beds.filter(status="occupied").count()
        out.append({"ward": str(bed_ward), "beds": n, "occupied": busy,
                    "rate": round(100 * busy / n, 1) if n else 0})
    return sorted(out, key=lambda r: r["ward"])
