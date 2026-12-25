from omni.vertical import T, Workflow

from . import services as s
from .models import Admission, Bed, Encounter

M = "hospital"
bed_flow = Workflow(Bed, M, {
    "clean": T(("cleaning",), "available", "change_bed"),
    "close": T(("available", "cleaning"), "closed", "change_bed", reason=True),
    "reopen": T(("closed",), "available", "change_bed"),
})
encounter_flow = Workflow(Encounter, M, {
    "close": T(("open",), "closed", "treat_encounter", "hospital.encounter.closed", "closed_at"),
    "bill": T(("closed",), "billed", "bill_encounter", "hospital.encounter.billed"),
    "cancel": T(("open",), "cancelled", "change_encounter", reason=True),
}, guards={"close": s.guard_close, "bill": s.guard_bill}, effects={"bill": s.effect_bill})
admission_flow = Workflow(Admission, M, {
    "discharge": T(("admitted",), "discharged", "treat_admission", "hospital.admission.discharged"),
    "bill": T(("discharged",), "billed", "bill_admission", "hospital.admission.billed"),
    "cancel": T(("admitted",), "cancelled", "change_admission", reason=True),
}, guards={"bill": s.guard_bill},
   effects={"discharge": s.effect_discharge, "bill": s.effect_bill, "cancel": s.effect_cancel_admission})
