from omni.vertical import VResource, side_menu

from . import services as s
from .models import Assignment, Position, Qualification, Swap, Unavailability
from .workflows import assignment_flow, swap_flow

M = "church_volunteers"
B = ["id", "entity_id"]
G = "Bénévoles"
PF = ["code", "name", "order", "is_active", "group_id", "needed"]
R = [
    VResource(model=Position, endpoint=f"{M}/positions", module=M, label="Postes de service", fields=B + PF,
              writable=PF, filters=set(), ordering="order"),
    VResource(model=Qualification, endpoint=f"{M}/qualifications", module=M, label="Bénévoles par poste", group=G,
              fields=B + ["member_id", "position_id", "since"], writable=["member_id", "position_id", "since"],
              filters={"position_id", "member_id"}),
    VResource(model=Unavailability, endpoint=f"{M}/unavailability", module=M, label="Indisponibilités", group=G,
              validate=s.validate_unavailability, fields=B + ["member_id", "start", "end", "reason"],
              writable=["member_id", "start", "end", "reason"], filters=set(), ordering="start"),
    VResource(model=Assignment, endpoint=f"{M}/rota", module=M, label="Planning des services", group=G,
              workflow=assignment_flow, validate=s.validate_assignment,
              fields=B + ["service_id", "position_id", "member_id", "status", "status_reason"],
              writable=["service_id", "position_id", "member_id"], filters={"service_id", "member_id"}),
    VResource(model=Swap, endpoint=f"{M}/swaps", module=M, label="Échanges de service", group=G, workflow=swap_flow,
              validate=s.validate_swap, fields=B + ["assignment_id", "replacement_id", "reason", "status"],
              writable=["assignment_id", "replacement_id", "reason"], filters=set()),
]
urlpatterns = [u for r in R for u in r.urls()]

from . import dashboard  # noqa: E402,F401

side_menu(M, "rota", "swaps")
