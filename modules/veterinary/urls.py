from omni.vertical import VResource

from . import services as s
from .models import Animal, Vaccination, Visit, VisitLine
from .workflows import visit_flow

M = "veterinary"
animals = VResource(model=Animal, endpoint=f"{M}/animals", module=M, label="Animaux", validate=s.validate_animal,
                    fields=["id", "entity_id", "owner_id", "name", "species", "breed", "sex", "birth_date",
                            "microchip", "weight", "deceased_on"],
                    writable=["owner_id", "name", "species", "breed", "sex", "birth_date", "microchip", "weight",
                              "deceased_on"],
                    filters={"owner_id", "species", "microchip", "name"}, ordering="name",
                    actions={"history": s.history})
visits = VResource(model=Visit, endpoint=f"{M}/visits", module=M, label="Consultations", workflow=visit_flow,
                   validate=s.validate_visit,
                   numbering={"setting": "numbering.visit_pattern", "name": "visit", "date_field": "date"},
                   fields=["id", "entity_id", "number", "animal_id", "date", "reason", "weight", "temperature",
                           "examination", "diagnosis", "total", "invoice_id", "status", "status_reason"],
                   writable=["animal_id", "date", "reason", "weight", "temperature", "examination", "diagnosis"],
                   filters={"animal_id", "date", "number"}, ordering="-date")
lines = VResource(model=VisitLine, endpoint=f"{M}/visit-lines", module=M, label="Soins et médicaments",
                  validate=s.validate_line,
                  fields=["id", "entity_id", "visit_id", "product_id", "description", "quantity", "unit_price",
                          "stock_move_id"],
                  writable=["visit_id", "product_id", "description", "quantity", "unit_price"],
                  filters={"visit_id", "product_id"}, extra={"amount": lambda x: str(x.amount)})
vaccinations = VResource(model=Vaccination, endpoint=f"{M}/vaccinations", module=M, label="Vaccinations",
                         validate=s.validate_vaccination,
                         fields=["id", "entity_id", "animal_id", "vaccine", "batch", "date", "booster_months",
                                 "next_due"],
                         writable=["animal_id", "vaccine", "batch", "date", "booster_months"],
                         filters={"animal_id", "vaccine", "next_due"}, ordering="next_due")
urlpatterns = animals.urls() + visits.urls() + lines.urls() + vaccinations.urls()

from . import dashboard  # noqa: E402,F401

# Side menu (docs/menu-lateral.md): the daily lists first.
from omni.vertical import side_menu  # noqa: E402

side_menu("veterinary", "visits", "animals", "vaccinations")
