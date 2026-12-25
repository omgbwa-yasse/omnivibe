from omni.vertical import T, Workflow

from . import services as s
from .models import Dispensation, Prescription

M = "pharmacy"
dispensation_flow = Workflow(Dispensation, M, {
    "dispense": T(("draft",), "done", "dispense_dispensation", "pharmacy.dispensation.done"),
    "cancel": T(("draft",), "cancelled", "change_dispensation", reason=True),
}, guards={"dispense": s.guard_dispense}, effects={"dispense": s.effect_dispense})
prescription_flow = Workflow(Prescription, M, {
    "cancel": T(("received",), "cancelled", "change_prescription", reason=True),
    "close": T(("partial",), "dispensed", "change_prescription", reason=True),
})
