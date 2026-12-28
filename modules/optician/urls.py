from omni.vertical import VResource

from . import services as s
from .models import EyePrescription, OpticalOrder, OrderLine
from .workflows import order_flow

M = "optician"
EYE = ["od_sphere", "od_cylinder", "od_axis", "od_addition", "og_sphere", "og_cylinder", "og_axis", "og_addition",
       "pupillary_distance"]
prescriptions = VResource(model=EyePrescription, endpoint=f"{M}/prescriptions", module=M,
                          label="Ordonnances de vue", validate=s.validate_prescription,
                          fields=["id", "entity_id", "customer_id", "prescriber", "date", *EYE],
                          writable=["customer_id", "prescriber", "date", *EYE], filters={"customer_id", "date"},
                          ordering="-date")
orders = VResource(model=OpticalOrder, endpoint=f"{M}/orders", module=M, label="Commandes d'équipement",
                   workflow=order_flow,
                   numbering={"setting": "numbering.order_pattern", "name": "order", "date_field": "date"},
                   fields=["id", "entity_id", "number", "customer_id", "prescription_id", "date", "laboratory_id",
                           "promised_on", "insurer_id", "insurer_amount", "deposit", "total", "invoice_id",
                           "ordered_at", "status", "status_reason"],
                   writable=["customer_id", "prescription_id", "date", "laboratory_id", "promised_on", "insurer_id",
                             "insurer_amount", "deposit"],
                   filters={"customer_id", "laboratory_id", "number", "date", "promised_on"}, ordering="-date")
lines = VResource(model=OrderLine, endpoint=f"{M}/order-lines", module=M, label="Lignes (monture, verres)",
                  validate=s.validate_line,
                  fields=["id", "entity_id", "order_id", "kind", "eye", "product_id", "description", "quantity",
                          "unit_price", "stock_move_id"],
                  writable=["order_id", "kind", "eye", "product_id", "description", "quantity", "unit_price"],
                  filters={"order_id", "kind"}, extra={"amount": lambda x: str(x.amount)})
urlpatterns = prescriptions.urls() + orders.urls() + lines.urls()

from . import dashboard  # noqa: E402,F401

# Side menu (docs/menu-lateral.md): the daily lists first.
from omni.vertical import side_menu  # noqa: E402

side_menu("optician", "orders", "prescriptions")
