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

from . import care as c  # noqa: E402
from .models import ImagingRequest, Surgery  # noqa: E402

imaging_flow = Workflow(ImagingRequest, M, {
    "schedule": T(("requested",), "scheduled", "change_imagingrequest", "hospital.imaging.scheduled"),
    "perform": T(("requested", "scheduled"), "performed", "perform_imagingrequest", "hospital.imaging.performed"),
    "report": T(("performed",), "reported", "report_imagingrequest", "hospital.imaging.reported"),
    "cancel": T(("requested", "scheduled"), "cancelled", "change_imagingrequest", reason=True),
}, guards={"report": c.guard_report}, effects={"perform": c.effect_perform})
surgery_flow = Workflow(Surgery, M, {
    "start": T(("planned",), "in_progress", "operate_surgery", "hospital.surgery.started"),
    "finish": T(("in_progress",), "done", "operate_surgery", "hospital.surgery.done"),
    "cancel": T(("planned",), "cancelled", "change_surgery", "hospital.surgery.cancelled", reason=True),
}, guards={"start": c.guard_start, "finish": c.guard_finish})
