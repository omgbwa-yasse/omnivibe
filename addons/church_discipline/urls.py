from omni.vertical import VResource, side_menu

from . import services as s
from .models import Case, CommitteeMember, Hearing, Measure, Recusal, RestorationStep
from .workflows import case_flow

M = "church_discipline"
B = ["id", "entity_id"]
G = "Discipline"
R = [
    VResource(model=Measure, endpoint=f"{M}/measures", module=M, label="Mesures",
              fields=B + ["code", "name", "order", "is_active", "needs_end"],
              writable=["code", "name", "order", "is_active", "needs_end"], filters=set(), ordering="order"),
    VResource(model=CommitteeMember, endpoint=f"{M}/committee", module=M, label="Comité de discipline", group=G,
              fields=B + ["member_id", "role", "since"], writable=["member_id", "role", "since"], filters=set()),
    VResource(model=Case, endpoint=f"{M}/cases", module=M, label="Dossiers", group=G, workflow=case_flow,
              validate=s.validate_case,
              fields=B + ["number", "member_id", "reported_on", "facts", "measure_id", "decision", "decided_on",
                          "measure_end", "status", "status_reason"],
              writable=["member_id", "reported_on", "facts"], filters={"number"}, ordering="-reported_on"),
    VResource(model=Recusal, endpoint=f"{M}/recusals", module=M, label="Récusations", validate=s.validate_recusal,
              fields=B + ["case_id", "committee_member_id", "reason"],
              writable=["case_id", "committee_member_id", "reason"], filters=set()),
    VResource(model=Hearing, endpoint=f"{M}/hearings", module=M, label="Auditions", validate=s.validate_hearing,
              fields=B + ["case_id", "date", "person_heard", "attendees", "notes"],
              writable=["case_id", "date", "person_heard", "attendees", "notes"], filters=set(), ordering="date"),
    VResource(model=RestorationStep, endpoint=f"{M}/restoration", module=M, label="Plan de restauration",
              fields=B + ["case_id", "order", "action", "due_on", "done_on"],
              writable=["case_id", "order", "action", "due_on", "done_on"], filters=set(), ordering="order"),
]
urlpatterns = [u for r in R for u in r.urls()]

from . import dashboard  # noqa: E402,F401

side_menu(M, "cases")
