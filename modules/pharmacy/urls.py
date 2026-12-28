from omni.vertical import VResource

from . import services as s
from .models import ControlledRegister, Dispensation, DispensationLine, Medicine, Prescription, PrescriptionLine
from .workflows import dispensation_flow, prescription_flow

M = "pharmacy"
medicines = VResource(model=Medicine, endpoint=f"{M}/medicines", module=M, label="Médicaments",
                      fields=["id", "entity_id", "product_id", "inn", "form", "strength", "atc_code",
                              "prescription_required", "controlled"],
                      writable=["product_id", "inn", "form", "strength", "atc_code", "prescription_required",
                                "controlled"],
                      filters={"inn", "form", "atc_code", "controlled", "prescription_required"}, ordering="inn")
prescriptions = VResource(model=Prescription, endpoint=f"{M}/prescriptions", module=M, label="Ordonnances",
                          workflow=prescription_flow, validate=s.validate_prescription,
                          numbering={"setting": "numbering.prescription_pattern", "name": "prescription",
                                     "date_field": "prescribed_on"},
                          fields=["id", "entity_id", "number", "patient_id", "prescriber", "prescribed_on",
                                  "insurer_id", "coverage_percent", "status", "status_reason"],
                          writable=["patient_id", "prescriber", "prescribed_on", "insurer_id", "coverage_percent"],
                          filters={"patient_id", "insurer_id", "number", "prescribed_on"}, ordering="-prescribed_on",
                          actions={"remaining": s.remaining})
prescription_lines = VResource(model=PrescriptionLine, endpoint=f"{M}/prescription-lines", module=M,
                               label="Lignes d'ordonnance", validate=s.validate_prescription_line,
                               fields=["id", "entity_id", "prescription_id", "medicine_id", "quantity", "dispensed",
                                       "dosage"],
                               writable=["prescription_id", "medicine_id", "quantity", "dosage"],
                               filters={"prescription_id", "medicine_id"})
dispensations = VResource(model=Dispensation, endpoint=f"{M}/dispensations", module=M, label="Délivrances",
                          workflow=dispensation_flow,
                          numbering={"setting": "numbering.dispensation_pattern", "name": "dispensation",
                                     "date_field": "date"},
                          fields=["id", "entity_id", "number", "date", "patient_id", "prescription_id", "total",
                                  "insurer_share", "invoice_id", "status", "status_reason"],
                          writable=["date", "patient_id", "prescription_id"],
                          filters={"patient_id", "prescription_id", "date", "number"}, ordering="-date")
dispensation_lines = VResource(model=DispensationLine, endpoint=f"{M}/dispensation-lines", module=M,
                               label="Lignes de délivrance", validate=s.validate_line,
                               fields=["id", "entity_id", "dispensation_id", "medicine_id", "quantity", "unit_price",
                                       "lots"],
                               writable=["dispensation_id", "medicine_id", "quantity", "unit_price"],
                               filters={"dispensation_id", "medicine_id"}, extra={"amount": lambda x: str(x.amount)})
register = VResource(model=ControlledRegister, endpoint=f"{M}/controlled-register", module=M,
                     label="Registre des stupéfiants",
                     fields=["id", "entity_id", "date", "medicine_id", "lot", "quantity", "patient_id", "prescriber",
                             "prescription_number", "dispensation_number"],
                     writable=[], filters={"medicine_id", "date", "patient_id", "lot"}, ordering="-date")
urlpatterns = (medicines.urls() + prescriptions.urls() + prescription_lines.urls() + dispensations.urls()
               + dispensation_lines.urls() + register.urls())

from . import dashboard  # noqa: E402,F401  (registers the indicators of /apps/pharmacy)

# Side menu (docs/menu-lateral.md): the daily lists first.
from omni.vertical import side_menu  # noqa: E402

side_menu("pharmacy", "dispensations", "prescriptions", "medicines")
