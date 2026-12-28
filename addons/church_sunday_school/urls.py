from omni.vertical import VResource, side_menu

from . import services as s
from .models import Child, Monitor, Pickup, Presence, SchoolClass, Session
from .workflows import session_flow

M = "church_sunday_school"
B = ["id", "entity_id"]
G = "École du dimanche"
CL = ["code", "name", "min_age", "max_age", "room", "capacity", "is_active"]
CH = ["name", "birth_date", "sex", "school_class_id", "parent_id", "parent_name", "parent_phone", "allergies",
      "medical_notes", "photo_consent", "is_active"]
R = [
    VResource(model=SchoolClass, endpoint=f"{M}/classes", module=M, label="Classes", fields=B + CL, writable=CL,
              validate=s.validate_class, filters=set(), ordering="min_age"),
    VResource(model=Monitor, endpoint=f"{M}/monitors", module=M, label="Moniteurs", validate=s.validate_monitor,
              fields=B + ["school_class_id", "member_id", "lead", "trained_on", "background_check"],
              writable=["school_class_id", "member_id", "lead", "trained_on", "background_check"], filters=set()),
    VResource(model=Child, endpoint=f"{M}/children", module=M, label="Enfants", group=G, fields=B + CH, writable=CH,
              validate=s.validate_child, filters={"school_class_id"}, ordering="name"),
    VResource(model=Pickup, endpoint=f"{M}/pickups", module=M, label="Personnes autorisées",
              fields=B + ["child_id", "name", "relationship", "phone", "code", "is_active"],
              writable=["child_id", "name", "relationship", "phone", "is_active"], validate=s.validate_pickup,
              filters=set()),
    VResource(model=Session, endpoint=f"{M}/sessions", module=M, label="Séances", group=G, workflow=session_flow,
              fields=B + ["school_class_id", "date", "lesson", "scripture", "memory_verse", "monitor_id", "status"],
              writable=["school_class_id", "date", "lesson", "scripture", "memory_verse", "monitor_id"],
              filters=set(), ordering="-date", actions={"check_in": s.check_in, "roll": s.roll},
              action_states={"check_in": ["open"]}),
    VResource(model=Presence, endpoint=f"{M}/presences", module=M, label="Arrivées et départs",
              fields=B + ["session_id", "child_id", "checked_in_at", "picked_up_by_id", "picked_up_at"], writable=[],
              filters=set(), actions={"check_out": s.check_out}),
]
urlpatterns = [u for r in R for u in r.urls()]

from . import dashboard  # noqa: E402,F401

side_menu(M, "sessions", "children")
