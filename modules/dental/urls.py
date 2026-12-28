from omni.vertical import VResource

from . import services as s
from .models import DentalPatient, ToothRecord, TreatmentItem, TreatmentPlan
from .workflows import plan_flow

M = "dental"
patients = VResource(model=DentalPatient, endpoint=f"{M}/patients", module=M, label="Patients",
                     fields=["id", "entity_id", "contact_id", "birth_date", "medical_alerts", "recall_months",
                             "last_visit", "next_recall"],
                     writable=["contact_id", "birth_date", "medical_alerts", "recall_months"],
                     filters={"contact_id", "next_recall"}, ordering="next_recall", actions={"chart": s.chart})
teeth = VResource(model=ToothRecord, endpoint=f"{M}/teeth", module=M, label="Schéma dentaire",
                  validate=s.validate_tooth, fields=["id", "entity_id", "patient_id", "tooth", "state", "note"],
                  writable=["patient_id", "tooth", "state", "note"], filters={"patient_id", "tooth", "state"},
                  ordering="tooth")
plans = VResource(model=TreatmentPlan, endpoint=f"{M}/plans", module=M, label="Plans de traitement (devis)",
                  workflow=plan_flow,
                  numbering={"setting": "numbering.plan_pattern", "name": "plan", "date_field": "date"},
                  fields=["id", "entity_id", "number", "patient_id", "date", "total", "accepted_at", "invoice_id",
                          "status", "status_reason"],
                  writable=["patient_id", "date"], filters={"patient_id", "number", "date"}, ordering="-date")
items = VResource(model=TreatmentItem, endpoint=f"{M}/items", module=M, label="Soins", validate=s.validate_item,
                  fields=["id", "entity_id", "plan_id", "tooth", "surface", "procedure", "result_state", "price",
                          "done_on"],
                  writable=["plan_id", "tooth", "surface", "procedure", "result_state", "price", "done_on"],
                  filters={"plan_id", "tooth"})
urlpatterns = patients.urls() + teeth.urls() + plans.urls() + items.urls()

from . import dashboard  # noqa: E402,F401

# Side menu (docs/menu-lateral.md): the daily lists first.
from omni.vertical import side_menu  # noqa: E402

side_menu("dental", "patients", "items", "plans")
