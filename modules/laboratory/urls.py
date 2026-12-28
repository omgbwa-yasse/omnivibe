from omni.vertical import VResource

from . import services as s
from .models import LabRequest, LabResult, LabTest
from .workflows import request_flow

M = "laboratory"
tests = VResource(model=LabTest, endpoint=f"{M}/tests", module=M, label="Catalogue des analyses",
                  fields=["id", "entity_id", "code", "name", "section", "specimen", "unit", "ref_low", "ref_high",
                          "critical_low", "critical_high", "ref_text", "price", "turnaround_hours", "order",
                          "is_active"],
                  writable=["code", "name", "section", "specimen", "unit", "ref_low", "ref_high", "critical_low",
                            "critical_high", "ref_text", "price", "turnaround_hours", "order", "is_active"],
                  filters={"code", "section", "specimen"}, ordering="order")
requests = VResource(model=LabRequest, endpoint=f"{M}/requests", module=M, label="Demandes d'analyses",
                     workflow=request_flow,
                     numbering={"setting": "numbering.request_pattern", "name": "request",
                                "date_field": "requested_on"},
                     fields=["id", "entity_id", "number", "patient_id", "prescriber", "requested_on", "priority",
                             "clinical_info", "fasting", "collected_at", "due_at", "validated_at", "validated_by_id",
                             "conclusion", "total", "invoice_id", "status", "status_reason"],
                     writable=["patient_id", "prescriber", "requested_on", "priority", "clinical_info", "fasting",
                               "conclusion"],
                     filters={"patient_id", "priority", "requested_on", "number"}, ordering="-requested_on",
                     actions={"report": s.report})
results = VResource(model=LabResult, endpoint=f"{M}/results", module=M, label="Résultats",
                    validate=s.validate_result,
                    fields=["id", "entity_id", "request_id", "test_id", "value", "text_value", "unit", "reference",
                            "flag", "price", "comment"],
                    writable=["request_id", "test_id", "value", "text_value", "comment"],
                    filters={"request_id", "test_id", "flag"})
urlpatterns = tests.urls() + requests.urls() + results.urls()

from . import dashboard  # noqa: E402,F401  (registers the indicators of /apps/laboratory)

# Side menu (docs/menu-lateral.md): the daily lists first.
from omni.vertical import side_menu  # noqa: E402

side_menu("laboratory", "requests", "results")
