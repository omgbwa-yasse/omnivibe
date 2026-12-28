from omni.vertical import VResource

from . import services as s
from .models import Administration, CarePlanItem, MedicationOrder, MonthlyBill, Resident, Room
from .workflows import resident_flow

M = "nursing_home"
rooms = VResource(model=Room, endpoint=f"{M}/rooms", module=M, label="Chambres", group="Configuration",
                  fields=["id", "entity_id", "code", "capacity", "monthly_rate"],
                  writable=["code", "capacity", "monthly_rate"], filters={"code"}, ordering="code")
residents = VResource(model=Resident, endpoint=f"{M}/residents", module=M, label="Résidents", workflow=resident_flow,
                      validate=s.validate_resident,
                      fields=["id", "entity_id", "contact_id", "payer_id", "room_id", "birth_date", "admitted_on",
                              "dependency", "care_fee", "diet", "allergies", "emergency_contact", "left_on", "status",
                              "status_reason"],
                      writable=["contact_id", "payer_id", "room_id", "birth_date", "admitted_on", "dependency",
                                "care_fee", "diet", "allergies", "emergency_contact"],
                      filters={"room_id", "payer_id", "dependency"}, actions={"bill_month": s.bill_month})
care = VResource(model=CarePlanItem, endpoint=f"{M}/care-plan", module=M, label="Plan de soins",
                 fields=["id", "entity_id", "resident_id", "need", "action", "frequency", "review_on", "is_active"],
                 writable=["resident_id", "need", "action", "frequency", "review_on", "is_active"],
                 filters={"resident_id", "is_active", "review_on"})
meds = VResource(model=MedicationOrder, endpoint=f"{M}/medications", module=M, label="Traitements",
                 validate=s.validate_order,
                 fields=["id", "entity_id", "resident_id", "medicine", "dose", "times", "start_on", "end_on",
                         "prescriber"],
                 writable=["resident_id", "medicine", "dose", "times", "start_on", "end_on", "prescriber"],
                 filters={"resident_id", "end_on"})
doses = VResource(model=Administration, endpoint=f"{M}/administrations", module=M, label="Prises de médicaments",
                  validate=s.validate_administration,
                  fields=["id", "entity_id", "order_id", "planned_at", "outcome", "note", "created_by_id"],
                  writable=["order_id", "planned_at", "outcome", "note"], filters={"order_id", "outcome"},
                  ordering="-planned_at")
bills = VResource(model=MonthlyBill, endpoint=f"{M}/bills", module=M, label="Factures mensuelles",
                  fields=["id", "entity_id", "resident_id", "month", "amount", "invoice_id"], writable=[],
                  filters={"resident_id", "month"}, ordering="-month")
urlpatterns = rooms.urls() + residents.urls() + care.urls() + meds.urls() + doses.urls() + bills.urls()

from . import dashboard  # noqa: E402,F401

# Side menu (docs/menu-lateral.md): the daily lists first.
from omni.vertical import side_menu  # noqa: E402

side_menu("nursing_home", "residents", "care-plan", "administrations")
